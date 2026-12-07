# dashboard_data

Held-out predictions and metrics from `experiment_3_persistence.ipynb`.
All fire intensity values (`max_frp`) are in MW. Re-running the notebook regenerates the CSV and JSON files.

## What this folder is

Experiment 3 asks whether a cell's recent fire history (persistence) helps predict `max_frp`, beyond weather, terrain and location. It compares four feature sets:

| Key | Features |
|---|---|
| W | weather + terrain + location |
| C | W + same-day fire count (nowcast) |
| P | W + previous-days fire history (usable as a forecast) |
| PC | W + previous-days history + same-day fire count |

The model is scikit-learn's HistGradientBoostingRegressor, trained on `log1p(max_frp)`. Each feature set is evaluated two ways, and each way has its own files.

## Where this sits among the experiments

| Experiment | Approach | Outcome |
|---|---|---|
| 1 | Year-blocked cross-validation with fold-specific imputation | Underfit (CV MAE about 24.6 MW); abandoned |
| 2 | Random 80/20 split, tuned XGBoost on a log target | Baseline: R² (log) 0.640 |
| 3 | Adds persistence features; evaluated on a random split (comparable to Experiment 2) and on a time-based split (stricter) | Persistence improves R² (log) under both designs. Best model PC: 0.671 on 2024+ and 0.654 on the random split |

Experiment 2's predictions live in `heldout_test_results.csv`, which this notebook does not generate.

## Evaluation designs

**Time-based split (the honest forecast test).** Fit on 2014-2023, tested on 2024 onward. The model never saw these rows or any later fire history.

**Random split (comparable to Experiment 2).** A random 20% of all days from 2014 onward, same recipe as Experiment 2. Neighbouring days of the same fire can sit in the training set, so this is a looser test in principle. In practice, persistence features gained slightly less here than on the time split (see results below).

Both use one row per grid cell and day with at least one fire detection.

## Results snapshot

R² (log scale) on each test set. Values are from the last notebook run; the notebook is the source of truth.

| Features | Time split (2024+) | Random split |
|---|---|---|
| W | 0.336 | 0.358 |
| P | 0.437 | 0.422 |
| C | 0.650 | 0.636 |
| PC | 0.671 | 0.654 |

The two test sets contain different rows, so compare features within a column, not across columns. Random-split C (0.636) is close to Experiment 2's 0.640.

## Files

| File | Split | Contents |
|---|---|---|
| `heldout_test_results_persistence.csv` | Time (2024+) | `grid_lat`, `grid_lon`, `acq_date` (YYYY-MM-DD), `actual_max_frp`, `predicted_max_frp`. Predictions from PC. Sorted by date. Same five-column format as Experiment 2's file. |
| `heldout_test_results_persistence_all_sets.csv` | Time (2024+) | Same rows and key columns, with one prediction column per feature set: `predicted_max_frp_W`, `_C`, `_P`, `_PC`. Use `_P` if the prediction must not depend on same-day information. |
| `heldout_random_split_persistence_all_sets.csv` | Random 20% | Same columns as the all-sets file above, on a random sample of days across all years. Use it for a full-period view or to compare against Experiment 2. |
| `metrics_persistence.json` | Time (2024+) | Test MAE, RMSE and R² (MW and log scale) per feature set, RMSE split by whether the cell had a detection the day before, and the split definition. Does not cover the random split. |

## Comparing results

- `heldout_test_results.csv` (Experiment 2) and `heldout_random_split_persistence_all_sets.csv` use the same kind of random split, so they are comparable.
- The 2024+ files are a stricter test on different rows and should not be compared directly with either random-split file.

## Notes

- Built from the parquet file without land/water labels, so water cells are included (about 1% of rows). Experiment 2 used the labelled land-only CSV, so small differences against it are expected.
- Predictions are of fire intensity given that a detection exists. They do not predict whether a fire will occur.
- C and PC use the same-day fire count, so they are nowcasts. W and P use only information available before the day in question.