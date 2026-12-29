"""Topic 7: tests the restocking rule and its safety buffer on past weeks.

Two rules are compared. The simple rule orders target stock minus available stock. The proposed rule
first estimates how much stock will be left when the new order arrives.

VN2 has no past stock levels, so stock is simulated. Every week the rule places an order, which
arrives after two full weeks and can be sold in the third week. Only data up to 8 April 2024 is used.
Tuning period: 12 June to 13 November 2023. Check period: 20 November 2023 to 8 April 2024.
Run from the repository root:  python -m src.week7_stock_simulation
"""
import json
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.week6_backtest import CUTOFF, FEATURES, H, trailing

ROOT = Path(__file__).resolve().parents[1]
START = pd.Timestamp("2023-05-15")          # first order date; the first 4 weeks are warm-up
SCORE_FROM, CHECK_FROM = pd.Timestamp("2023-06-12"), pd.Timestamp("2023-11-20")
OPTIONS = [("proposed", d) for d in (0, 4, 7, 8, 9)] + [("simple", d) for d in (7, 8)]   # buffer in days of forecast sales


def load():
    df = pd.read_csv(ROOT / "data/processed/vn2_prepared.csv", parse_dates=["week"])
    df = df[df["week"] <= CUTOFF]
    df["pair"] = df["Store"].astype(str) + "_" + df["Product"].astype(str)
    raw = df.pivot(index="pair", columns="week", values="sales")
    oos = df.pivot(index="pair", columns="week", values="out_of_stock").astype(bool)
    return raw, oos, df.groupby("pair")["StoreFormat"].first().loc[raw.index].to_numpy()


def weekly_forecasts(raw, oos, fmt):
    """3-week forecasts for every order date. The model is trained again every 4 weeks on past data only."""
    weeks, y, o, n = raw.columns, raw.mask(oos).to_numpy(float), oos.to_numpy(float), raw.shape[1]
    warnings.simplefilter("ignore")
    mean = lambda a: np.nanmean(a, axis=1)
    f = {"last_1": y, "mean_4": trailing(y, 4, mean), "mean_13": trailing(y, 13, mean), "mean_26": trailing(y, 26, mean),
         "zero_share_13": trailing(y, 13, lambda a: (a == 0).mean(axis=1)), "oos_13": trailing(o, 13, lambda a: a.mean(axis=1))}
    ly, label = np.full_like(y, np.nan), np.full_like(y, np.nan)
    for i in range(n):
        if i + 1 - 52 >= 0:
            w = y[:, i + 1 - 52: i + 1 - 52 + H]
            ly[:, i] = np.where(np.isnan(w).all(axis=1), np.nan, np.nansum(w, axis=1))
        if i + H < n:
            label[:, i] = y[:, i + 1: i + 1 + H].sum(axis=1)
    f["last_year_window"] = ly

    def table(i):
        t = pd.DataFrame({k: v[:, i] for k, v in f.items()})
        t["week_of_year"] = int((weeks[i] + pd.Timedelta(weeks=1)).isocalendar().week)
        t["store_format"] = fmt
        return t[FEATURES]

    params = json.loads((ROOT / "evaluation/week5_run_config.json").read_text())["candidates"]["A"]["parameters"]
    out, model = {}, None
    first = weeks.get_loc(START)
    for i in range(first, n):
        if (i - first) % 4 == 0:
            X, L = [], []
            for j in range(max(0, i - 104), i - H + 1, 2):
                ok = ~np.isnan(label[:, j])
                X.append(table(j)[ok]); L.append(label[ok, j])
            model = lgb.LGBMRegressor(**params).fit(pd.concat(X), np.concatenate(L), categorical_feature=["store_format"])
        out[i] = np.maximum(model.predict(table(i)), 0)
    return out


def order_quantity(rule, forecast, on_hand, incoming1, incoming2, buffer_days):
    """Order quantity, rounded up, never below zero."""
    week = forecast / H
    buffer = week * buffer_days / 7
    if rule == "proposed":
        left = np.maximum(on_hand + incoming1 - week, 0)      # end of week 1
        left = np.maximum(left + incoming2 - week, 0)         # end of week 2, just before the order arrives
        need = week + buffer - left
    else:
        need = forecast + buffer - on_hand - incoming1 - incoming2
    return np.maximum(np.ceil(np.round(need, 6)), 0)


def simulate(raw, oos, fmt, forecasts, rule, buffer_days):
    demand, known, weeks = raw.to_numpy(float), ~oos.to_numpy(bool), raw.columns
    order_dates = sorted(forecasts)
    # assumed starting stock: exactly the target level of the rule
    stock = np.ceil(forecasts[order_dates[0]] * (1 + buffer_days / 7 / H))
    incoming1 = incoming2 = np.zeros(len(stock))
    rows = []
    for i in order_dates[:-1]:
        q = order_quantity(rule, forecasts[i], stock, incoming1, incoming2, buffer_days)
        stock = stock + incoming1                          # delivery at the start of week i+1
        d = np.where(known[:, i + 1], demand[:, i + 1], 0)  # true demand is unknown in stockout weeks
        served = np.minimum(stock, d)
        stock = stock - served
        rows.append(pd.DataFrame(dict(week=weeks[i + 1], pair=raw.index, store_format=fmt, demand=d, served=served,
                                      leftover=stock, order=q, scored=known[:, i + 1])))
        incoming1, incoming2 = incoming2, q
    return pd.concat(rows, ignore_index=True)


def measures(d):
    d = d[d.scored]
    return dict(product_weeks=len(d), fill_rate=round(d.served.sum() / d.demand.sum(), 4),
                leftover_weeks=round(d.leftover.sum() / d.demand.sum(), 2))


def main():
    raw, oos, fmt = load()
    fc = weekly_forecasts(raw, oos, fmt)
    rows, monthly = [], []
    for rule, b in OPTIONS:
        s = simulate(raw, oos, fmt, fc, rule, b)
        s = s[s.week >= SCORE_FROM]
        parts = {"all 43 weeks": s, "tuning, first 23 weeks": s[s.week < CHECK_FROM], "check, last 20 weeks": s[s.week >= CHECK_FROM],
                 "all, StoreFormat 1": s[s.store_format == 1], "all, StoreFormat 2": s[s.store_format == 2]}
        k = s[s.scored]
        g = k.groupby(k.week.dt.strftime("%Y-%m"))[["demand", "served", "leftover"]].sum()
        monthly.append(pd.DataFrame(dict(rule=rule, buffer_days=b, month=g.index, sales=g.demand.values, fill_rate=(g.served / g.demand).round(4).values,
                                         leftover_weeks=(g.leftover / g.demand).round(2).values)))
        for period, g in parts.items():
            m = measures(g)
            rows.append(dict(rule=rule, buffer_days=b, period=period, **m,
                             meets_nfr2=bool(m["fill_rate"] >= 0.90 and m["leftover_weeks"] <= 2)))
    t = pd.DataFrame(rows)
    t.to_csv(ROOT / "evaluation/week7_buffer_comparison.csv", index=False)
    pd.concat(monthly).to_csv(ROOT / "evaluation/week7_buffer_monthly.csv", index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
