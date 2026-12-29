"""AI service V2 (Topic 7): sales forecast plus restocking suggestion.

V1 (src/ai_service.py) is reused unchanged, including its model, checks and review rule.
V2 adds one stage: it compares the forecast with the stock and suggests how many units to order.

    from src.ai_service_v2 import integrated_service_v2
    response = integrated_service_v2(payload)      # V1 payload plus a "stock" section

V2 only suggests. It has no function that places an order (RAI3).
"""
import json
import math
import time
from datetime import date
from functools import lru_cache
from typing import List, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError, model_validator

import src.ai_service as v1

SERVICE_VERSION = "ai-service-v2"
HORIZON = 3


class Stock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    as_of: date
    on_hand: StrictInt = Field(ge=0)
    incoming_week_1: StrictInt = Field(ge=0)
    incoming_week_2: StrictInt = Field(ge=0)


class RestockSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_quantity: StrictInt = Field(ge=0)
    forecast_units: float = Field(ge=0, allow_inf_nan=False)
    buffer_units: float = Field(ge=0, allow_inf_nan=False)
    on_hand: StrictInt = Field(ge=0)
    incoming_week_1: StrictInt = Field(ge=0)
    incoming_week_2: StrictInt = Field(ge=0)
    stock_when_order_arrives: float = Field(ge=0, allow_inf_nan=False)
    status: Literal["SUGGESTION"]
    needs_manager_approval: Literal[True]
    warnings: List[str]

    @model_validator(mode="after")
    def quantity_matches_parts(self):
        if self.order_quantity != plan(self.forecast_units, self.on_hand, self.incoming_week_1, self.incoming_week_2)["order"]:
            raise ValueError("order quantity does not match its parts")
        return self


@lru_cache(maxsize=1)
def policy():
    return json.loads((v1.ROOT / "config/week7_restock_policy.json").read_text(encoding="utf-8"))


def plan(forecast, on_hand, incoming_1, incoming_2):
    """Proposed restocking rule.

    1. Expected sales for one week = 3-week forecast / 3.
    2. Estimate the stock left after week 1 and week 2, just before a new order arrives (FR3).
    3. Order = week 3 sales + safety buffer - stock left (FR4), whole units and never below zero (FR5).
    Sales that are already lost before the order arrives are not ordered again.
    """
    week = forecast / HORIZON
    buffer = week * policy()["buffer_days"] / 7
    after_1 = max(on_hand + incoming_1 - week, 0)
    after_2 = max(after_1 + incoming_2 - week, 0)
    runs_out = on_hand + incoming_1 < week or after_1 + incoming_2 < week
    return dict(buffer=buffer, left=after_2, runs_out=runs_out, order=max(math.ceil(round(week + buffer - after_2, 6)), 0))


def stock_check(stock, origin_date):
    """Return (action, reason, stock). Runs before the model."""
    try:
        s = Stock.model_validate(stock)
    except ValidationError as e:
        return "REFUSE", "ST-01 invalid stock data: " + ", ".join(sorted({x["type"] for x in e.errors()})), None
    if s.as_of.isoformat() != str(origin_date):
        return "REFUSE", "ST-02 stock data is not from the forecast date", None
    if max(s.on_hand, s.incoming_week_1, s.incoming_week_2) > policy()["max_plausible_stock"]:
        return "REVIEW", "ST-03 a stock value is implausibly high", None
    return "ALLOW", "", s


def suggest(forecast, s):
    """Restocking stage: expected stock (FR3), order quantity with a safety buffer (FR4, FR5)."""
    p = plan(forecast, s.on_hand, s.incoming_week_1, s.incoming_week_2)
    warnings = ["LOW_STOCK: stock may run out before the new order arrives"] if p["runs_out"] else []
    return RestockSuggestion(order_quantity=p["order"], forecast_units=forecast, buffer_units=round(p["buffer"], 3),
                             on_hand=s.on_hand, incoming_week_1=s.incoming_week_1, incoming_week_2=s.incoming_week_2,
                             stock_when_order_arrives=round(p["left"], 3), status="SUGGESTION",
                             needs_manager_approval=True, warnings=warnings)


def integrated_service_v2(payload):
    t0 = time.perf_counter()
    resp = dict(action="REFUSE", forecast=None, restock=None, message="", reason="", model_called=False, execution_status="OK",
                versions=dict(service=SERVICE_VERSION, parent=v1.SERVICE_VERSION, restock_policy=policy()["policy_id"], buffer_days=policy()["buffer_days"]))
    try:
        body = dict(payload)
        action, reason, stock = stock_check(body.pop("stock", None), body.get("origin_date"))
        if action == "ALLOW":
            r = v1.integrated_service(body)            # V1 with all its controls
            action, reason = r["action"], r["reason"]
            resp.update(model_called=r["model_called"], execution_status=r["execution_status"])
            resp["versions"].update(model=r["versions"]["model"], config=r["versions"]["config"])
            if action == "ALLOW":
                suggestion = suggest(r["result"]["forecast_units"], stock)
                resp.update(forecast=r["result"], restock=suggestion.model_dump(mode="json"))
        resp.update(action=action, reason=reason)
    except Exception as e:                             # safe failure: no forecast, no quantity
        resp.update(action="REVIEW", forecast=None, restock=None, reason=f"ERR {type(e).__name__}", execution_status="ERROR")
    resp["message"] = {"ALLOW": "Suggestion only. The store manager approves or changes the quantity.",
                       "REVIEW": "No automatic suggestion. The store manager must review this product.",
                       "REFUSE": "Request refused. Correct the input and send it again."}[resp["action"]]
    resp["latency_seconds"] = round(time.perf_counter() - t0, 5)
    return resp
