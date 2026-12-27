"""Topic 6 readiness check: rolling-origin backtest of the Topic 5 decision.

Tests LightGBM (A) against the rule-based baseline (C) on 12 past dates. Only history up to
8 April 2024 is used, so the held-out weeks and the 10 evaluation items' answers are never read.
For each date the model is trained again on data up to that date only.
Run from the repository root:  python src/week6_backtest.py
"""
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
H = 3
CUTOFF = pd.Timestamp("2024-04-08")
ORIGINS = list(pd.date_range(end="2024-03-18", periods=12, freq="28D"))
FEATURES = ["last_1", "mean_4", "mean_13", "mean_26", "zero_share_13", "oos_13",
            "last_year_window", "week_of_year", "store_format"]


def trailing(a, k, fn):
    """Apply fn over the last k columns ending at each week (fewer at the start)."""
    return np.stack([fn(a[:, max(0, i - k + 1): i + 1]) for i in range(a.shape[1])], axis=1)


def main():
    df = pd.read_csv(ROOT / "data/processed/vn2_prepared.csv", parse_dates=["week"])
    df = df[df["week"] <= CUTOFF]
    df["pair"] = df["Store"].astype(str) + "_" + df["Product"].astype(str)
    raw = df.pivot(index="pair", columns="week", values="sales")
    oos = df.pivot(index="pair", columns="week", values="out_of_stock").astype(bool)
    fmt = df.groupby("pair")["StoreFormat"].first().loc[raw.index].to_numpy()
    weeks = raw.columns
    y = raw.mask(oos).to_numpy(float)           # stockout weeks are not demand (FR2)
    o = oos.to_numpy(float)
    n = len(weeks)

    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore")
        m = lambda a: np.nanmean(a, axis=1)
        feats = {"last_1": y, "mean_4": trailing(y, 4, m), "mean_13": trailing(y, 13, m),
                 "mean_26": trailing(y, 26, m),
                 "zero_share_13": trailing(y, 13, lambda a: (a == 0).mean(axis=1)),
                 "oos_13": trailing(o, 13, lambda a: a.mean(axis=1))}
    ly = np.full_like(y, np.nan)
    label = np.full_like(y, np.nan)
    for i in range(n):
        a, b = i + 1 - 52, i + 1 - 52 + H
        if a >= 0:
            w = y[:, a:b]
            ly[:, i] = np.where(np.isnan(w).all(axis=1), np.nan, np.nansum(w, axis=1))
        if i + H < n:
            label[:, i] = y[:, i + 1: i + 1 + H].sum(axis=1)   # NaN if the window has a stockout
    feats["last_year_window"] = ly
    woy = np.array([(w + pd.Timedelta(weeks=1)).isocalendar().week for w in weeks], float)

    def table(i):
        t = pd.DataFrame({k: v[:, i] for k, v in feats.items()})
        t["week_of_year"] = int(woy[i]); t["store_format"] = fmt
        return t[FEATURES]

    params = json.loads((ROOT / "evaluation/week5_run_config.json").read_text())["candidates"]["A"]["parameters"]
    iso = weeks.isocalendar().week.to_numpy(int)
    out = []
    for origin in ORIGINS:
        i = weeks.get_loc(origin)
        X, L = [], []
        for j in range(max(0, i - 104), i - H + 1, 2):
            ok = ~np.isnan(label[:, j])
            X.append(table(j)[ok]); L.append(label[ok, j])
        model = lgb.LGBMRegressor(**params).fit(pd.concat(X), np.concatenate(L), categorical_feature=["store_format"])
        a = np.maximum(model.predict(table(i)), 0)
        # rule-based baseline, factors from data up to this origin only
        s = pd.Series(np.nanmean(y[:, : i + 1], axis=0)).groupby(iso[: i + 1]).mean()
        s = s / s.mean()
        base = np.nanmean(y[:, i - 12: i + 1] / s.loc[iso[i - 12: i + 1]].to_numpy(), axis=1)
        c = np.nan_to_num(base) * s.loc[iso[i + 1: i + 1 + H]].sum()
        out.append(pd.DataFrame({"origin": origin.date(), "pair": raw.index, "store_format": fmt,
                                 "lightgbm": a, "baseline": c, "actual": label[:, i]}))
    r = pd.concat(out)
    r.to_csv(ROOT / "evaluation/week6_backtest_pairs.csv", index=False, float_format="%.4f")
    r = r.dropna(subset=["actual"])
    r["ensemble"] = (r.lightgbm + r.baseline) / 2
    w = lambda g, k: (g[k] - g.actual).abs().sum() / g.actual.sum()
    rows = [{"origin": k, "scored_pairs": len(g), **{f"wape_{m_}": round(w(g, m_), 4) for m_ in ["lightgbm", "baseline", "ensemble"]}}
            for k, g in r.groupby("origin")]
    rows.append({"origin": "ALL", "scored_pairs": len(r), **{f"wape_{m_}": round(w(r, m_), 4) for m_ in ["lightgbm", "baseline", "ensemble"]}})
    t = pd.DataFrame(rows); t.to_csv(ROOT / "evaluation/week6_backtest.csv", index=False)
    print(t.to_string(index=False))
    for f, g in r.groupby("store_format"):
        print("StoreFormat", f, len(g), {m_: round(w(g, m_), 4) for m_ in ["lightgbm", "baseline", "ensemble"]})


if __name__ == "__main__":
    main()
