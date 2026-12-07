#!/usr/bin/env python3
"""
Canadian Wildfire demo: FastAPI backend + static front-end, served on localhost.

Run from the repo root:   python demo/app.py
Then open:                http://127.0.0.1:8000

Needs these files next to this script (produced by the notebook export cell):
    wildfire_xgb_model.ubj           XGBoost model in its portable native format
    wildfire_preprocessor.joblib     fitted imputer / scaler / encoder
    (wildfire_final_pipeline.joblib is only a fallback)
    wildfire_features.py             rebuilds engineered features from raw inputs
    model_metadata.json              feature lists + held-out test metrics
    heldout_test_full.csv            real held-out rows: actual, predicted, raw model inputs
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

REQUIRED_FILES = [
    "wildfire_features.py",
    "model_metadata.json",
    "heldout_test_full.csv",
]
PORTABLE = ["wildfire_xgb_model.ubj", "wildfire_preprocessor.joblib"]
LEGACY = "wildfire_final_pipeline.joblib"
missing = [f for f in REQUIRED_FILES if not (HERE / f).exists()]
if not all((HERE / f).exists() for f in PORTABLE) and not (HERE / LEGACY).exists():
    missing += PORTABLE
if missing:
    sys.exit(
        "\nMissing files in " + str(HERE) + ":\n  - " + "\n  - ".join(missing)
        + "\n\nCopy them from the notebook's demo_artifacts/ folder (see README_DEMO.md).\n"
    )

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from wildfire_features import engineer_features  # noqa: E402  (file lives next to app.py)

warnings.filterwarnings("ignore")

# ----------------------------------------------------------------------------
# Settings (override with environment variables if you like)
# ----------------------------------------------------------------------------
HOST = os.environ.get("DEMO_HOST", "127.0.0.1")
PORT = int(os.environ.get("DEMO_PORT", "8000"))
NODES_PER_PROVINCE = int(os.environ.get("DEMO_NODES_PER_PROVINCE", "6"))
MODERATE_MW = float(os.environ.get("DEMO_MODERATE_MW", "10"))   # >= moderate anomaly
HIGH_MW = float(os.environ.get("DEMO_HIGH_MW", "40"))           # >= high-risk thermal halo
WIND_MS_TO_KMH = 3.6        # WS10M from NASA POWER is metres/second; set to 1.0 if yours is km/h
DEMO_YEAR = 2023            # only day-of-year matters to the model

# ----------------------------------------------------------------------------
# Provinces: approximate bounding boxes (used for placing nodes inside the blocks)
# and a rough lat/lon -> province rule set. Display-only, not survey-grade.
# ----------------------------------------------------------------------------
PROVINCES = {
    "YT":  {"name": "Yukon",              "lat": (60.0, 69.6), "lon": (-141.0, -123.8)},
    "NT":  {"name": "NWT",                "lat": (60.0, 68.0), "lon": (-136.0, -102.0)},
    "NU":  {"name": "Nunavut",            "lat": (60.0, 75.0), "lon": (-110.0, -65.0)},
    "BC":  {"name": "British Columbia",   "lat": (48.3, 60.0), "lon": (-139.0, -114.0)},
    "AB":  {"name": "Alberta",            "lat": (49.0, 60.0), "lon": (-120.0, -110.0)},
    "SK":  {"name": "Saskatchewan",       "lat": (49.0, 60.0), "lon": (-110.0, -101.4)},
    "MB":  {"name": "Manitoba",           "lat": (49.0, 60.0), "lon": (-102.0, -95.0)},
    "ON":  {"name": "Ontario",            "lat": (41.7, 56.9), "lon": (-95.2, -74.3)},
    "QC":  {"name": "Quebec",             "lat": (45.0, 62.5), "lon": (-79.5, -57.0)},
    "NL":  {"name": "Newfoundland",       "lat": (46.5, 60.4), "lon": (-64.5, -52.5)},
    "MAR": {"name": "Maritimes",          "lat": (43.4, 48.1), "lon": (-67.5, -59.7)},
}


def province_of(lat: float, lon: float) -> str | None:
    if lat >= 60.0:
        if lon < (-136.0 if lat >= 65.0 else -124.0):
            return "YT" if lon > -141.5 else None
        if lat < 62.6 and -79.6 < lon < -63.0:
            return "QC"
        if lon < (-102.0 if lat < 64.0 else -110.0):
            return "NT"
        return "NU"
    if lon < -141.5 or lat < 41.7:
        return None
    # Newfoundland & Labrador (checked before Quebec)
    if lat >= 51.3 and lon >= -64.2:
        return "NL"
    if 46.4 <= lat < 51.8 and -59.6 <= lon <= -52.4:
        return "NL"
    # Maritimes
    if lat < 48.1 and lon > -67.6 and lon < -59.5:
        return "MAR"
    # West of Ontario
    bc_east = -120.0
    if lat < 53.8:
        bc_east = -120.0 + (53.8 - max(lat, 49.0)) / 4.8 * 6.0
    if lon < bc_east:
        return "BC"
    if lon < -110.0:
        return "AB"
    if lon < -101.7:
        return "SK"
    if lon < -95.0:
        return "MB"
    # Ontario / Quebec boundary
    if lat >= 48.0:
        on_qc = -79.4
    elif lat > 45.0:
        on_qc = -79.4 + (48.0 - lat) * (4.7 / 3.0)
    else:
        on_qc = -74.7
    if lon < on_qc:
        return "ON"
    if lon < -57.0:
        return "QC"
    return None


# ----------------------------------------------------------------------------
# Load model + data once at start-up
# ----------------------------------------------------------------------------
print("Loading model and held-out data ...")
class PortableModel:
    """preprocessor (sklearn) + XGBoost loaded from its native file; same .predict() as the pipeline."""

    def __init__(self, preprocessor, booster_file: Path, log_target: bool):
        from xgboost import XGBRegressor
        self.pre = preprocessor
        self.xgb = XGBRegressor()
        self.xgb.load_model(str(booster_file))
        try:
            self.xgb.set_params(device="cpu")   # model may have been trained on a GPU
        except Exception:
            pass
        self.log_target = log_target

    def predict(self, X):
        z = self.xgb.predict(self.pre.transform(X))
        return np.expm1(z) if self.log_target else z


_meta_early = json.loads((HERE / "model_metadata.json").read_text())
if all((HERE / f).exists() for f in PORTABLE):
    print("Model: portable XGBoost file + preprocessor")
    PIPELINE = PortableModel(joblib.load(HERE / "wildfire_preprocessor.joblib"),
                             HERE / "wildfire_xgb_model.ubj",
                             bool(_meta_early.get("log_target", True)))
else:
    print("Model: pickled pipeline (use the portable files if this fails to load)")
    PIPELINE = joblib.load(HERE / LEGACY)
    try:  # trained on a Colab GPU? predict on CPU here
        PIPELINE.named_steps["model"].regressor_.set_params(device="cpu")
    except AttributeError:
        try:
            PIPELINE.named_steps["model"].set_params(device="cpu")
        except Exception:
            pass

METADATA = json.loads((HERE / "model_metadata.json").read_text())
DF = pd.read_csv(HERE / "heldout_test_full.csv", parse_dates=["acq_date"])

DYNAMIC = ["T2M", "RH2M", "WS10M", "PRECTOTCORR"]
INDICES = ["ffmc", "isi", "bui", "fwi"]
OTHER_DEFAULTS = INDICES + ["fire_count"]
ALL_DEFAULT_COLS = DYNAMIC + OTHER_DEFAULTS

DF["week"] = np.minimum(52, (DF["acq_date"].dt.dayofyear - 1) // 7 + 1)

_cells = DF[["grid_lat", "grid_lon"]].drop_duplicates()
_cell_province = {(r.grid_lat, r.grid_lon): province_of(r.grid_lat, r.grid_lon)
                  for r in _cells.itertuples(index=False)}
DF["province"] = [_cell_province[(a, b)] for a, b in zip(DF["grid_lat"], DF["grid_lon"])]
DF_CANADA = DF[DF["province"].notna()].copy()

# ---- seasonal "standard" conditions: national and per province-week medians ----
NATIONAL_WEEK = DF_CANADA.groupby("week")[ALL_DEFAULT_COLS].median()
OVERALL_MEDIAN = DF_CANADA[ALL_DEFAULT_COLS].median()
_pw = DF_CANADA.groupby(["province", "week"])
PROV_WEEK_MEDIAN = _pw[ALL_DEFAULT_COLS].median()
PROV_WEEK_COUNT = _pw.size()


def _nearest_week(week: int, index) -> int:
    weeks = np.asarray(list(index))
    return int(weeks[np.abs(weeks - week).argmin()])


def national_defaults(week: int) -> dict:
    w = _nearest_week(week, NATIONAL_WEEK.index)
    row = NATIONAL_WEEK.loc[w]
    return {c: (float(row[c]) if pd.notna(row[c]) else float(OVERALL_MEDIAN[c]))
            for c in DYNAMIC}


def province_defaults(province: str, week: int) -> dict:
    nat_w = _nearest_week(week, NATIONAL_WEEK.index)
    key = (province, week)
    use_prov = key in PROV_WEEK_COUNT.index and PROV_WEEK_COUNT[key] >= 15
    out = {}
    for c in ALL_DEFAULT_COLS:
        v = PROV_WEEK_MEDIAN.loc[key, c] if use_prov else NATIONAL_WEEK.loc[nat_w, c]
        if pd.isna(v):
            # fire-weather indices stay missing (the model has a flag for that);
            # other columns fall back to the overall median
            v = np.nan if c in INDICES else OVERALL_MEDIAN[c]
        out[c] = float(v) if pd.notna(v) else np.nan
    return out


# ---- demo nodes: the most fire-active held-out grid cells in each province ----
def build_nodes() -> list[dict]:
    g = (DF_CANADA.groupby(["province", "grid_lat", "grid_lon"])
         .agg(n=("week", "size"),
              elevation=("elevation", "median"),
              distance_km=("distance_km", "median"),
              fuel_type=("fuel_type", lambda s: s.mode().iloc[0] if not s.mode().empty else "Unknown"),
              fire_count=("fire_count", "median"))
         .reset_index())
    nodes = []
    for code, box in PROVINCES.items():
        sub = g[g["province"] == code].sort_values("n", ascending=False)
        lat0, lat1 = box["lat"]
        lon0, lon1 = box["lon"]
        chosen: list[tuple[float, float]] = []
        for r in sub.itertuples(index=False):
            x = min(0.92, max(0.08, (r.grid_lon - lon0) / (lon1 - lon0)))
            y = min(0.92, max(0.08, 1.0 - (r.grid_lat - lat0) / (lat1 - lat0)))
            if any((x - cx) ** 2 + (y - cy) ** 2 < 0.13 ** 2 for cx, cy in chosen):
                continue  # keep dots from stacking on top of each other
            chosen.append((x, y))
            nodes.append({
                "id": f"{code}_{r.grid_lat}_{r.grid_lon}",
                "province": code,
                "lat": float(r.grid_lat), "lon": float(r.grid_lon),
                "x": round(x, 4), "y": round(y, 4),
                "elevation": float(r.elevation) if pd.notna(r.elevation) else 0.0,
                "distance_km": float(r.distance_km) if pd.notna(r.distance_km) else 0.0,
                "fuel_type": str(r.fuel_type),
                "fire_count": float(r.fire_count) if pd.notna(r.fire_count) else 1.0,
                "heldout_rows": int(r.n),
            })
            if len(chosen) >= NODES_PER_PROVINCE:
                break
    return nodes


NODES = build_nodes()
print(f"Held-out rows: {len(DF):,} ({len(DF_CANADA):,} placed on the map) | map nodes: {len(NODES)}")

# ---- slider ranges taken from the data (wind converted to km/h) ----
def _rng(series: pd.Series, scale: float = 1.0, lo_floor=None, hi_cap=None):
    lo = float(np.floor(series.quantile(0.005) * scale))
    hi = float(np.ceil(series.quantile(0.995) * scale))
    if lo_floor is not None:
        lo = max(lo, lo_floor)
    if hi_cap is not None:
        hi = min(hi, hi_cap)
    return lo, hi


_t = _rng(DF_CANADA["T2M"])
_w = _rng(DF_CANADA["WS10M"], WIND_MS_TO_KMH, lo_floor=0)
_h = _rng(DF_CANADA["RH2M"], lo_floor=0, hi_cap=100)
_p = _rng(DF_CANADA["PRECTOTCORR"], lo_floor=0)
SLIDERS = {
    "temperature": {"min": _t[0], "max": _t[1], "step": 1, "unit": "°C"},
    "wind":        {"min": 0.0, "max": max(_w[1], 20.0), "step": 1, "unit": "km/h"},
    "humidity":    {"min": 0.0, "max": 100.0, "step": 1, "unit": "%"},
    "precip":      {"min": 0.0, "max": max(_p[1], 5.0), "step": 0.5, "unit": "mm/day"},
}

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def week_start(week: int) -> date:
    return date(DEMO_YEAR, 1, 1) + timedelta(days=(week - 1) * 7)


def week_label(week: int) -> str:
    return f"Week {week} ({MONTHS[week_start(week).month - 1]})"


def risk_of(mw: float) -> str:
    return "high" if mw >= HIGH_MW else "moderate" if mw >= MODERATE_MW else "low"


def predict_nodes(week: int, scenario: dict | None) -> np.ndarray:
    """Predict max FRP (MW) for every node; scenario=None means seasonal standard."""
    mid_week = week_start(week) + timedelta(days=3)
    rows = []
    for n in NODES:
        d = province_defaults(n["province"], week)
        if scenario is not None:
            d.update(T2M=scenario["T2M"], WS10M=scenario["WS10M"],
                     RH2M=scenario["RH2M"], PRECTOTCORR=scenario["PRECTOTCORR"])
        rows.append({"acq_date": mid_week, "grid_lat": n["lat"], "grid_lon": n["lon"],
                     "elevation": n["elevation"], "distance_km": n["distance_km"],
                     "fuel_type": n["fuel_type"], **d,
                     "fire_count": d["fire_count"] if pd.notna(d["fire_count"]) else n["fire_count"]})
    X = engineer_features(pd.DataFrame(rows))
    return np.clip(PIPELINE.predict(X), 0, None)


# ----------------------------------------------------------------------------
# API
# ----------------------------------------------------------------------------
app = FastAPI(title="Canadian Wildfire demo", version="1.0")


class Scenario(BaseModel):
    week: int = Field(31, ge=1, le=52)
    temperature_c: float = Field(..., ge=-60, le=60)
    wind_kmh: float = Field(..., ge=0, le=300)
    humidity_pct: float = Field(..., ge=0, le=100)
    precipitation_mm: float = Field(0.0, ge=0, le=500)


@app.get("/api/health")
def health():
    return {"status": "ok", "heldout_rows": len(DF), "nodes": len(NODES)}


@app.get("/api/config")
def config():
    metrics = METADATA.get("heldout_test_metrics", {})
    return {
        "model": {
            "name": METADATA.get("final_model", "XGBoost"),
            "target": METADATA.get("predicts", "max_frp (MW)"),
            "metrics": metrics,
            "heldout_rows": len(DF),
        },
        "sliders": SLIDERS,
        "thresholds": {"moderate_mw": MODERATE_MW, "high_mw": HIGH_MW},
        "provinces": [{"code": c, "name": p["name"]} for c, p in PROVINCES.items()],
        "default_week": 31,
        "weeks": 52,
        "week_labels": {w: week_label(w) for w in range(1, 53)},
    }


@app.get("/api/seasonal")
def seasonal(week: int = Query(31, ge=1, le=52)):
    d = national_defaults(week)
    return {
        "week": week,
        "label": week_label(week),
        "temperature_c": round(d["T2M"], 1),
        "wind_kmh": round(d["WS10M"] * WIND_MS_TO_KMH, 1),
        "humidity_pct": round(d["RH2M"], 1),
        "precipitation_mm": round(d["PRECTOTCORR"], 1),
    }


@app.post("/api/predict")
def predict(s: Scenario):
    scenario = {"T2M": s.temperature_c, "WS10M": s.wind_kmh / WIND_MS_TO_KMH,
                "RH2M": s.humidity_pct, "PRECTOTCORR": s.precipitation_mm}
    both = predict_nodes(s.week, scenario)
    base = predict_nodes(s.week, None)
    out_nodes = []
    for n, p, b in zip(NODES, both, base):
        out_nodes.append({
            "id": n["id"], "province": n["province"], "lat": n["lat"], "lon": n["lon"],
            "x": n["x"], "y": n["y"], "fuel_type": n["fuel_type"],
            "elevation": round(n["elevation"], 1),
            "predicted_mw": round(float(p), 2), "baseline_mw": round(float(b), 2),
            "risk": risk_of(float(p)),
        })
    summary = []
    for code, meta in PROVINCES.items():
        vals = [n for n in out_nodes if n["province"] == code]
        if not vals:
            continue
        mw = [v["predicted_mw"] for v in vals]
        summary.append({"code": code, "name": meta["name"], "nodes": len(vals),
                        "max_mw": round(max(mw), 2), "mean_mw": round(float(np.mean(mw)), 2),
                        "high": sum(v["risk"] == "high" for v in vals)})
    return {"week": s.week, "label": week_label(s.week),
            "week_start": week_start(s.week).isoformat(),
            "thresholds": {"moderate_mw": MODERATE_MW, "high_mw": HIGH_MW},
            "nodes": out_nodes, "provinces": summary}


@app.get("/api/heldout")
def heldout(week: int = Query(31, ge=1, le=52), limit: int = Query(700, ge=50, le=3000)):
    """Real held-out test rows (actual vs predicted) for the selected week of the year."""
    sub = DF_CANADA[DF_CANADA["week"] == week]
    if sub.empty:
        raise HTTPException(404, "No held-out rows for this week")
    mae_week = float((sub["actual_max_frp"] - sub["predicted_max_frp"]).abs().mean())
    mae_all = float((DF["actual_max_frp"] - DF["predicted_max_frp"]).abs().mean())
    shown = sub.sample(min(limit, len(sub)), random_state=7)
    pts = [{"lat": r.grid_lat, "lon": r.grid_lon, "date": r.acq_date.strftime("%Y-%m-%d"),
            "province": r.province, "actual": round(r.actual_max_frp, 3),
            "predicted": round(r.predicted_max_frp, 3)}
           for r in shown.itertuples(index=False)]
    return {"week": week, "label": week_label(week), "rows_in_week": int(len(sub)),
            "shown": len(pts), "mae_week": round(mae_week, 3),
            "mae_all": round(mae_all, 3), "points": pts}


# ---- static front-end (must be mounted last) ----
@app.get("/")
def index():
    return FileResponse(HERE / "static" / "index.html")


app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


if __name__ == "__main__":
    import uvicorn
    print(f"\nOpen http://{HOST}:{PORT}  (Ctrl+C to stop)\n")
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")
