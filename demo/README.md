# Wildfire Model Results Demo

This directory contains the locally runnable UI for exploring genuine held-out wildfire-intensity model results.

## Run locally

From the repository root:

```bash
python3 -m http.server 8000 --directory demo
```

Then open <http://localhost:8000>.

Do not open `index.html` directly with a `file://` URL. The browser must load the CSV and JSON files through the local HTTP server. Stop the server with `Ctrl+C`.

The demo has no build step. It loads the D3 geographic projection module from `esm.sh`, so the map requires an internet connection on first load.

## Included data

- 39,978 held-out grid-day observations across 3,100 Canadian 0.5° grid cells
- Observation dates from January 1, 2014 through July 31, 2026
- Actual maximum daily FRP from the prepared NASA FIRMS-derived dataset
- Predictions produced by the fitted XGBoost log-target pipeline
- Held-out metrics and model details from `model_metadata.json`

The browser reads `data/heldout_test_results.csv` and `data/model_metadata.json`. It does not generate synthetic values or run the Python model.

## What the UI supports

- Home, Map, and About navigation
- Plain-language province/territory summaries
- Regional fire markers with optional technical grid-cell drill-down
- Model-estimate, satellite-observation, and model-error map colouring
- Date and location selection using the nearest available held-out record
- Actual-versus-predicted history for a selected cell
- Model identity and held-out performance metrics

## Scope

This is a historical evaluation demo. The model estimates maximum daily FRP where fire activity has already been detected and uses same-day fire count as an input. It is not a real-time feed, a fire-occurrence model, or a future wildfire forecast.

The deployable model package is stored in `../artifacts/`. A future inference API can load that package and accept the 17 features listed in its metadata.
