# Getting the values for the demo page

All values come from `dashboard_data/`. Fire intensity (`max_frp`) is in MW.
Every row is a grid cell and day with at least one fire detection.
The files are produced by `experiment_3_persistence.ipynb`; re-running the notebook regenerates them.

## Files and columns
| File | Rows | Columns |
|---|---|---|
| heldout_test_results_persistence.csv | Test set, 2024 onward | grid_lat, grid_lon, acq_date, actual_max_frp, predicted_max_frp (model PC) |
| heldout_test_results_persistence_all_sets.csv | Same rows | Above, with predicted_max_frp_W, _C, _P, _PC |
| heldout_random_split_persistence_all_sets.csv | Random 20% of all days | Same columns as the all-sets file |
| metrics_persistence.json | Time split only | See below |

Model keys: W = weather, terrain and location. P = W plus previous-days history (no same-day information, so usable for forecasting). C = W plus same-day count. PC = history plus same-day count (a nowcast).

## What to show and where it comes from
- **Headline metrics (time split):** `metrics_persistence.json`, key `test_metrics`. Each feature set has `MAE (MW)`, `RMSE (MW)`, `R2`, `RMSE (log)` and `R2 (log)`.
- **Detection yesterday vs not:** key `test_rmse_log_by_subset` and `share_test_rows_with_detection_yesterday`.
- **Map or scatter of predictions:** use grid_lat, grid_lon, acq_date, actual_max_frp and the predicted column you want.
- **Random-split metrics:** not stored in a file. Compute them from the random-split CSV:

```python
import pandas as pd, numpy as np
from sklearn.metrics import mean_absolute_error, r2_score
df = pd.read_csv("heldout_random_split_persistence_all_sets.csv")
for k in ["W", "P", "C", "PC"]:
    y = df["actual_max_frp"]
    p = df[f"predicted_max_frp_{k}"].clip(lower=0)
    print(k, mean_absolute_error(y, p), r2_score(y, p), r2_score(np.log1p(y), np.log1p(p)))
```

- **Fire-size breakdown:** group rows by actual_max_frp into 0-10, 10-25, 25-50, 50-100, 100-250, 250-500 and over 500 MW, then average actual and predicted per group.
- **Uncertainty range for a prediction:** take rows whose predicted value is close to the requested one (for example within ±20%), then use the 10th and 90th percentile of actual_max_frp. This approximates the report's 80% range, which uses cross-validation predictions, so the numbers will differ slightly.

## Rules for labels
- Do not compare time-split numbers with random-split numbers. They use different rows.
- Time-split rows are the stricter test (model trained on 2014 to 2023).
- PC and C use same-day information, so label them "nowcast". P and W use only earlier information.
- State that the page shows intensity of detected fires, not fire occurrence.
- Large fires are under-predicted. Show ranges, not single numbers.

## Live predictions
The CSVs only support showing existing predictions. A page that predicts from typed-in conditions needs an exported model, such as the nowcast model from the earlier experiment, rather than these files.