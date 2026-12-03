"""Fill grid_type ("land" / "water") in wildfire_grid_dataset.csv.

Setup:   pip install global-land-mask pandas
Run:     python label_land_water.py wildfire_grid_dataset.csv wildfire_grid_labeled.csv
"""
import sys

import pandas as pd
from global_land_mask import globe

src = sys.argv[1] if len(sys.argv) > 1 else "wildfire_grid_dataset.csv"
dst = sys.argv[2] if len(sys.argv) > 2 else "wildfire_grid_labeled.csv"

df = pd.read_csv(src)

# Classify each unique coordinate once (3,977 instead of ~204k rows).
coords = df[["grid_lat", "grid_long"]].drop_duplicates().copy()
is_land = globe.is_land(coords["grid_lat"].values, coords["grid_long"].values)
coords["grid_type"] = ["land" if x else "water" for x in is_land]

df = df.drop(columns=["grid_type"]).merge(coords, on=["grid_lat", "grid_long"], how="left")
df = df[["grid_lat", "grid_long", "acq_date", "grid_type"]]
df.to_csv(dst, index=False)

print(df["grid_type"].value_counts())
print(f"Saved to {dst}")