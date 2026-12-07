# Deployable Model Artifacts

This directory contains the fitted wildfire-intensity pipeline and the files needed to load it:

- `wildfire_final_pipeline.joblib`: fitted scikit-learn/XGBoost pipeline
- `wildfire_features.py`: custom feature transformer required during deserialization
- `model_metadata.json`: expected features, package versions, split details, and held-out metrics
- `requirements.txt`: pinned runtime dependencies

The target is maximum daily Fire Radiative Power (MW) for a 0.5° grid cell where fire activity has been detected. Because `fire_count_log` is a same-day input, the current model supports intensity estimation/nowcasting rather than future fire occurrence forecasting.

Use a Python environment matching `requirements.txt`, import `wildfire_features`, then load the pipeline with `joblib.load`. Supply a pandas DataFrame whose columns match `feature_columns` in `model_metadata.json`.
