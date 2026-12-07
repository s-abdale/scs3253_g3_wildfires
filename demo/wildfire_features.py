"""Rebuilds the engineered model inputs from raw user-entered values."""
import numpy as np
import pandas as pd

FEATURES = ['T2M', 'RH2M', 'WS10M', 'precipitation_log', 'ffmc', 'isi', 'bui', 'fwi', 'elevation', 'day_of_year_sin', 'day_of_year_cos', 'cwfis_missing', 'grid_lat', 'grid_lon', 'distance_km', 'fire_count_log', 'fuel_type']
FIRE_INDICES = ["ffmc", "isi", "bui", "fwi"]


def engineer_features(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["acq_date"] = pd.to_datetime(df["acq_date"])
    for col in FIRE_INDICES:                      # optional inputs
        if col not in df:
            df[col] = np.nan
    df["cwfis_missing"] = df[FIRE_INDICES].isna().any(axis=1).astype(int)
    doy = df["acq_date"].dt.dayofyear
    df["day_of_year_sin"] = np.sin(2 * np.pi * doy / 365.25)
    df["day_of_year_cos"] = np.cos(2 * np.pi * doy / 365.25)
    df["precipitation_log"] = np.log1p(df["PRECTOTCORR"].clip(lower=0))
    df["fire_count_log"] = np.log1p(df["fire_count"].clip(lower=0))
    return df[FEATURES]
