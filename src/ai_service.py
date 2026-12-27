"""AI forecasting service (Topic 6).

Forecasts total sales of one store-product pair over the next 3 weeks with the LightGBM model
selected in Topic 5. Five stages: input check -> prepare -> model -> validate -> output check.

    from src.ai_service import integrated_service
    response = integrated_service(payload)

The service only recommends. It never places an order (RAI3).
"""
import json
import math
import time
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import List, Literal

import lightgbm as lgb
import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, ValidationError

ROOT = Path(__file__).resolve().parents[1]
SERVICE_VERSION = "ai-service-v1"
FEATURES = ["last_1", "mean_4", "mean_13", "mean_26", "zero_share_13", "oos_13",
            "last_year_window", "week_of_year", "store_format"]


# ---------------------------------------------------------------- contracts
class HistoryWeek(BaseModel):
    model_config = ConfigDict(extra="forbid")
    week: date
    sales: float = Field(ge=0, allow_inf_nan=False)
    out_of_stock: StrictBool


class ForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: str
    store: StrictInt
    product: StrictInt
    origin_date: date
    horizon_weeks: StrictInt
    history: List[HistoryWeek] = Field(min_length=1)


class ForecastResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    store: int
    product: int
    forecast_units: float = Field(ge=0, allow_inf_nan=False)
    units: Literal["units, total over 3 weeks"]
    target_weeks: List[date] = Field(min_length=3, max_length=3)
    status: Literal["RECOMMENDATION"]
    needs_review: bool
    warnings: List[str]


# ---------------------------------------------------------------- saved files
def _json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def assets():
    """Load the saved model, reference tables and policies once."""
    return dict(model=lgb.Booster(model_file=str(ROOT / "models/lightgbm_vn2_v1.txt")),
                ref=_json("models/reference_v1.json"),
                inp=_json("config/input_policy_v1.json"),
                out=_json("config/output_policy_v1.json"),
                cfg=_json("config/integration_configs_v1.json"))


def get_config(config_id=None):
    c = assets()["cfg"]
    return next(x for x in c["configs"] if x["id"] == (config_id or c["promoted_id"]))


# ---------------------------------------------------------------- stage 1: input check
def input_check(payload):
    """Return (action, reason, request). REVIEW and REFUSE stop before the model."""
    p = assets()["inp"]
    try:
        r = ForecastRequest.model_validate(payload)
    except ValidationError as e:
        # name the problem types only; submitted values and unknown field names are never repeated
        kinds = sorted({x["type"] for x in e.errors()})
        return "REFUSE", "IN-01 invalid input: " + ", ".join(kinds), None
    if r.source_id not in p["authorised_sources"]:
        return "REFUSE", "IN-02 unauthorised data source", None
    if f"{r.store}_{r.product}" not in assets()["ref"]["store_format"]:
        return "REFUSE", "IN-03 unknown store-product pair", None
    if r.horizon_weeks != p["horizon_weeks"]:
        return "REFUSE", "IN-04 only a 3-week horizon is supported", None
    cutoff = date.fromisoformat(p["model_data_cutoff"])
    age = (r.origin_date - cutoff).days
    if r.origin_date.weekday() != 0 or age < 0:
        return "REFUSE", "IN-04 forecast date must be a Monday on or after the model data cut-off", None
    weeks = [h.week for h in r.history]
    if max(weeks) > r.origin_date:
        return "REFUSE", "IN-05 history contains data from after the forecast date", None
    if weeks[-1] != r.origin_date or any((b - a).days != 7 for a, b in zip(weeks, weeks[1:])):
        return "REFUSE", "IN-05 history must be ordered weekly records ending at the forecast date", None
    if len(weeks) > p["max_history_weeks"]:
        return "REFUSE", "IN-05 history is too long", None
    if age > 7 * p["max_weeks_after_cutoff"]:
        return "REVIEW", "IN-04 model is out of date and must be retrained", None
    if len(weeks) < p["min_history_weeks"]:
        return "REVIEW", "IN-06 fewer than 13 weeks of history", None
    if all(h.out_of_stock for h in r.history[-13:]):
        return "REVIEW", "IN-07 out of stock in all of the last 13 weeks, so demand is unknown", None
    if max(h.sales for h in r.history) > p["max_plausible_weekly_sales"]:
        return "REVIEW", "IN-06 a weekly sales value is implausibly high", None
    return "ALLOW", "", r


# ---------------------------------------------------------------- stage 2: prepare
def make_features(y, oos, t, store_format, horizon=3):
    """Topic 5 features at week t. y = weekly sales with stockout weeks set to missing (FR2)."""
    upto = y.loc[:t]
    nxt = t + pd.Timedelta(weeks=1)
    start = nxt - pd.Timedelta(weeks=52)
    ly = y.loc[start: start + pd.Timedelta(weeks=horizon - 1)]
    return dict(last_1=upto.iloc[-1], mean_4=upto.iloc[-4:].mean(), mean_13=upto.iloc[-13:].mean(),
                mean_26=upto.iloc[-26:].mean(), zero_share_13=(upto.iloc[-13:] == 0).mean(),
                oos_13=oos.loc[:t].iloc[-13:].mean(), last_year_window=ly.sum(min_count=1),
                week_of_year=int(nxt.isocalendar().week), store_format=int(store_format))


def prepare(r):
    idx = pd.DatetimeIndex([h.week for h in r.history])
    oos = pd.Series([h.out_of_stock for h in r.history], index=idx)
    y = pd.Series([h.sales for h in r.history], index=idx, dtype=float).mask(oos)
    fmt = assets()["ref"]["store_format"][f"{r.store}_{r.product}"]
    x = make_features(y, oos, pd.Timestamp(r.origin_date), fmt)
    return y, np.array([[x[f] for f in FEATURES]], dtype=float)


def target_weeks(r):
    return pd.date_range(pd.Timestamp(r.origin_date) + pd.Timedelta(weeks=1), periods=r.horizon_weeks, freq="7D")


# ---------------------------------------------------------------- stage 3: model
def invoke(x):
    return float(max(assets()["model"].predict(x)[0], 0.0))


def baseline(y, r):
    """Rule-based seasonal 13-week average (Topic 5, Candidate C). Used only as a cross-check."""
    s = assets()["ref"]["season"]
    f = lambda idx: np.array([s[str(w)] for w in idx.isocalendar().week])
    base = (y / f(y.index)).iloc[-13:].mean()
    return 0.0 if np.isnan(base) else float(base * f(target_weeks(r)).sum())


# ---------------------------------------------------------------- stages 4 and 5: validate, output check
def validate(value, r, warnings, needs_review):
    return ForecastResult(store=r.store, product=r.product, forecast_units=round(value, 3),
                          units="units, total over 3 weeks", target_weeks=[d.date() for d in target_weeks(r)],
                          status="RECOMMENDATION", needs_review=needs_review, warnings=warnings)


def output_check(value, base, y, r, cfg):
    if value > r.horizon_weeks * y.max():
        return "REVIEW", "OUT-02 forecast is above the highest level seen in the history"
    gap, t = abs(value - base), cfg["review_threshold"]
    if t is not None and gap >= cfg["min_gap_units"] and gap / max(value, base) > t:
        return "REVIEW", "OUT-03 model and rule-based baseline disagree"
    return "ALLOW", ""


# ---------------------------------------------------------------- service
def _run(payload, cfg):
    t0 = time.perf_counter()
    held = None
    resp = dict(action="REVIEW", result=None, message="", reason="", model_called=False,
                execution_status="OK", versions=dict(service=SERVICE_VERSION, config=cfg["id"],
                model=assets()["ref"]["model_id"], input_policy=assets()["inp"]["policy_id"],
                output_policy=assets()["out"]["policy_id"], schema=assets()["out"]["schema_version"]))
    try:
        action, reason, r = input_check(payload)
        if action == "ALLOW":
            y, x = prepare(r)
            warnings = []
            if len(r.history) < assets()["inp"]["short_history_weeks"]:
                warnings.append("SHORT_HISTORY: less than one year of sales history, so the forecast is less reliable")
            resp["model_called"] = True
            value = invoke(x)
            if not math.isfinite(value):
                raise ValueError("non-finite forecast")
            base = baseline(y, r)
            action, reason = output_check(value, base, y, r, cfg)
            result = validate(value, r, warnings, action == "REVIEW")
            if action == "ALLOW":
                resp["result"] = result.model_dump(mode="json")
            else:
                held = dict(reason=reason, baseline_units=round(base, 3), **result.model_dump(mode="json"))
        resp.update(action=action, reason=reason)
    except Exception as e:                     # safe failure: no forecast and no internal details
        held = None
        resp.update(action="REVIEW", result=None, reason=f"ERR {type(e).__name__}", execution_status="ERROR")
    resp["message"] = {"ALLOW": "Recommendation only. The store manager decides the order.",
                       "REVIEW": "No automatic forecast. The store manager must review this product.",
                       "REFUSE": "Request refused. Correct the input and send it again."}[resp["action"]]
    resp["latency_seconds"] = round(time.perf_counter() - t0, 5)
    return resp, held


def run_service(payload, cfg):
    """Run with a given configuration (used for the A3 comparison)."""
    return _run(payload, cfg)[0]


def integrated_service(payload):
    """Application entry point. Uses the promoted configuration."""
    return run_service(payload, get_config())


def review_details(payload, cfg=None):
    """Held forecast and reason for the manager's review screen, or None if nothing is held."""
    return _run(payload, cfg or get_config())[1]
