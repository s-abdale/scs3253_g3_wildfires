# Canadian Wildfire localhost demo

FastAPI backend + static dashboard. It serves a block map of Canada where every dot is a real
held-out grid cell, coloured by the model's predicted max fire radiative power (MW).

## 1. Files you must add to this `demo/` folder

Copy these from the notebook's `demo_artifacts/` output:

| File | Used for |
|---|---|
| `wildfire_xgb_model.ubj` | the XGBoost model in its portable native format |
| `wildfire_preprocessor.joblib` | fitted imputer, scaler and encoder |
| `wildfire_features.py` | rebuilds engineered features from raw inputs |
| `model_metadata.json` | model name + held-out metrics shown in the UI |
| `heldout_test_full.csv` | real held-out rows (actual, predicted, raw inputs) |
| `requirements.txt` | pinned library versions from the training runtime |

`wildfire_final_pipeline.joblib` is only a fallback and is not needed when the two files above are present.
`heldout_test_results.csv` (the deliverable with the five required columns) is not read by the app.
Use the **latest** `train_and_export_cell.py`: older versions did not write `heldout_test_full.csv`.

## 2. Install and run (from the repo root)

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r demo/requirements.txt -r demo/requirements-app.txt
python demo/app.py
```

Open http://127.0.0.1:8000

If the pinned `requirements.txt` will not install on your Python version, install the libraries
unpinned instead:
`pip install numpy pandas scikit-learn xgboost joblib fastapi uvicorn`.
The saved model is a pickle, so keep scikit-learn and xgboost close to the training versions
(see `requirements.txt`) or you may get warnings or load errors.

Change host or port: `DEMO_PORT=9000 python demo/app.py`.

### Troubleshooting: `XGBoostError: input stream corrupted`

That error comes from loading a *pickled* XGBoost model. It means either the local `xgboost` version
differs from the training runtime's, or the file was damaged when copied. Use the portable
`wildfire_xgb_model.ubj` (the app prefers it automatically) and check the copy with the SHA-256
values the export cell prints (Windows: `certutil -hashfile demo\\wildfire_xgb_model.ubj SHA256`).

## 3. What the controls do

- **Timeline Step**: week of the year (1 to 52). Seasonal conditions, and the day-of-year the model sees, follow it.
- **Temperature, Wind, Humidity, Precipitation**: what-if values applied to every node.
  Wind is entered in km/h and converted to m/s for the model (`WIND_MS_TO_KMH` in `app.py`).
- **Reset to Seasonal Standard**: sets the sliders to the national median for that week.
- Fire-weather indices (FFMC, ISI, BUI, FWI) and fire count are held at the seasonal median of each
  province, so they do not react to the sliders.
- Each node also shows the prediction at the seasonal standard, so you can see what your conditions changed.
- The **Held-out Results** panel plots real test rows (actual vs predicted) for the selected week.

There is no soil-moisture column in the dataset, so the third slider is relative humidity,
which is a real model input.

## 4. API

| Endpoint | Purpose |
|---|---|
| `GET /api/config` | metrics, slider ranges, thresholds |
| `GET /api/seasonal?week=31` | seasonal standard conditions |
| `POST /api/predict` | `{week, temperature_c, wind_kmh, humidity_pct, precipitation_mm}` returns per-node predictions |
| `GET /api/heldout?week=31` | real held-out rows for that week |
| `GET /api/health` | quick check |

Interactive docs: http://127.0.0.1:8000/docs

## 5. Tweaks

`app.py` top section: `NODES_PER_PROVINCE` (default 6), `DEMO_MODERATE_MW` (10) and `DEMO_HIGH_MW` (40)
risk thresholds. Province assignment uses approximate boundaries; it is for display only.
