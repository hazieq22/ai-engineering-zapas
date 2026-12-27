"""Rebuilds the Topic 5 LightGBM model with the same data, features and settings, and saves it.

Topic 5 trained the model inside the notebook and did not save it. This script saves the model so
the service can load it. No setting is changed. Run from the repository root:  python -m src.train_model
"""
import json
from hashlib import sha256
from pathlib import Path

import lightgbm as lgb
import pandas as pd

from src.ai_service import FEATURES, make_features

ROOT = Path(__file__).resolve().parents[1]
ORIGIN, H = pd.Timestamp("2024-04-08"), 3


def main():
    manifest = json.loads((ROOT / "data/week3_vn2_manifest.json").read_text())
    path = ROOT / manifest["output"]["file"]
    assert sha256(path.read_bytes()).hexdigest() == manifest["output"]["sha256"], "data does not match the manifest"
    df = pd.read_csv(path, parse_dates=["week"])
    df = df[df["week"] <= ORIGIN]
    df["pair"] = df["Store"].astype(str) + "_" + df["Product"].astype(str)

    rows = []
    origins = pd.date_range(ORIGIN - pd.Timedelta(weeks=104), ORIGIN - pd.Timedelta(weeks=H), freq="7D")[::2]
    for _, g in df.groupby("pair"):
        g = g.set_index("week").sort_index()
        y = g["sales"].mask(g["out_of_stock"])
        for t in origins:
            win = pd.date_range(t + pd.Timedelta(weeks=1), periods=H, freq="7D")
            if g["out_of_stock"].loc[win].any():           # label touches a stockout: skip (FR2)
                continue
            rows.append({**make_features(y, g["out_of_stock"], t, g["StoreFormat"].iloc[0]),
                         "label": float(g["sales"].loc[win].sum())})
    train = pd.DataFrame(rows)
    params = json.loads((ROOT / "evaluation/week5_run_config.json").read_text())["candidates"]["A"]["parameters"]
    model = lgb.LGBMRegressor(**params).fit(train[FEATURES], train["label"], categorical_feature=["store_format"])
    (ROOT / "models").mkdir(exist_ok=True)
    model.booster_.save_model(str(ROOT / "models/lightgbm_vn2_v1.txt"))

    # reference tables: approved pairs with their store format, and the baseline's seasonal factors
    wide = df.pivot(index="pair", columns="week", values="sales").mask(
        df.pivot(index="pair", columns="week", values="out_of_stock").astype(bool))
    s = wide.mean().to_frame("d")
    s["wk"] = s.index.isocalendar().week.values
    s = s.groupby("wk")["d"].mean()
    s = s / s.mean()
    ref = dict(model_id=f"lightgbm-{lgb.__version__}-vn2-v1", trained_to=str(ORIGIN.date()), training_rows=len(train),
               season={str(k): float(v) for k, v in s.items()},
               store_format={k: int(v) for k, v in df.groupby("pair")["StoreFormat"].first().items()})
    (ROOT / "models/reference_v1.json").write_text(json.dumps(ref, indent=1), encoding="utf-8")
    print("Saved models/lightgbm_vn2_v1.txt |", len(train), "training rows")


if __name__ == "__main__":
    main()
