The backend tests pass: every endpoint responds and the province mapping is correct. I'm now writing the README and requirements, then checking the page renders in a browser before zipping.

The browser works with no console errors. Let me look at the page and then exercise the controls.

I've built the localhost demo as `wildfire_demo_app.zip`, and I also had to update `train_and_export_cell.py`. I ran the demo in a headless browser with the sliders, node click and reset button, and it worked with no console errors. That was against a model trained on synthetic data, not your real one.

**Why the export cell changed**
The earlier CSV didn't have the other inputs the model needs, such as elevation, distance, fuel type and fire count. The cell now also writes `heldout_test_full.csv`. Re-run the new version, even if you already ran the old one.

**How to run it**
1. Unzip at the repo root, which creates `demo/`.
2. Copy these five files from the notebook's `demo_artifacts/` into `demo/`:
   - `wildfire_final_pipeline.joblib`
   - `wildfire_features.py`
   - `model_metadata.json`
   - `heldout_test_full.csv`
   - `requirements.txt`
3. From the repo root, run:
   ```
   python -m venv .venv && source .venv/bin/activate
   pip install -r demo/requirements.txt -r demo/requirements-app.txt
   python demo/app.py
   ```
4. Open http://127.0.0.1:8000.

On Windows, activate with `.venv\Scripts\activate`. If the app finds a file missing, it names it and exits. `demo/README_DEMO.md` has the rest, including the API list. FastAPI's interactive docs are at `/docs`.

**What you get**
- A FastAPI backend that loads the joblib model once and serves the predictions. There is no external service and nothing needs the internet.
- A dark dashboard in the style of your mock: a week slider, condition sliders and a block map of Canada. Each dot is a real held-out grid cell, coloured low, moderate or high at 10 and 40 MW. These thresholds are my choice and are set at the top of `app.py`.
- A model card showing your real held-out MAE, RMSE and log R². I did not copy the mock's 92.4% accuracy and F1 figures, because this is a regression model.
- A province summary table.
- A scatter of real held-out actual vs predicted values for the selected week.

**Behaviours to know**
- **Humidity slider:** the third slider is relative humidity instead of soil moisture, since the dataset has no soil moisture. Humidity is a real model input.
- **Held-fixed inputs:** the fire-weather indices and fire count stay at each province's seasonal median, so they don't react to the sliders. The page says so.
- **Node selection:** each province shows up to six of its most fire-active held-out cells, so the map stays readable.
- **Province assignment:** provinces come from approximate boundary rules, which is good enough for display. The rules placed 27 test cities correctly, but they are not exact at the borders.
- **Package versions:** `requirements.txt` pins the Colab package versions. If one won't install on your Python, install the packages unpinned. The README lists the command. The saved model is a pickle, so keep scikit-learn and xgboost close to the Colab versions to avoid load warnings.

Files are in `/mnt/user-data/outputs`:
- `wildfire_demo_app.zip`
- `train_and_export_cell.py`