# Presentation overview (5 minutes, 5 slides after the title)

Audience: management. Explain terms once (FRP, log scale, R²) and keep numbers to a few.

**Core message:** Machine learning can estimate how intense a detected wildfire is.
It works well for typical fires and under-predicts the largest ones.
Recent fire history gives a small forecasting ability when same-day information is unavailable.

## Slide 1: Problem and data (about 50 s)
- Problem: estimate wildfire intensity (Fire Radiative Power, MW) to support resource allocation.
- Target: maximum daily FRP in a 0.5° grid cell, on days with a detected fire.
- Data: five public sources (satellite fires, weather, fire weather indices, elevation, fuel types) combined into 203,744 cell-days across 3,977 cells, 2014 to July 2026.
- Say once: this estimates intensity of detected fires, not whether a fire will start.

## Slide 2: Approach (about 60 s)
- Pipeline: automated collection, 0.5° grid, nearest-match joins for weather, stations, terrain and fuel.
- Models: linear regression (baseline), XGBoost, neural network, and gradient boosting for the persistence study.
- Key decision: predict on a log scale because intensity runs from under 1 MW to over 4,000 MW.
- Three experiments: year-blocked validation (underfit), random split (final nowcast), time-based split with history features.

## Slide 3: Main result (about 60 s)
- Best model: XGBoost, MAE 21.8 MW, about 30% better than guessing the median.
- R² 0.64 on the log scale, 0.44 in MW.
- Biggest driver: the same-day detection count (MAE 27.0 to 21.9 MW). Weather and terrain add little.
- Model choice matters less: XGBoost beat linear regression by only 6.8% MAE.

## Slide 4: Does recent fire history help? (about 60 s)
- Question: can the previous days replace the same-day count, so the model works as a forecast?
- Yes, moderately: history raises R² (log) from 0.34 to 0.44 on future years (2024 onward).
- Best model (history plus same-day count): 0.671.
- The result held on both a random split and a future-years split, so the test was not just flattered by the random split.

## Slide 5: Demo, limits and next steps (about 70 s)
- Live demo (30 s): enter conditions, show predicted MW and the 80% range. Point out that wide ranges mean high uncertainty.
- Limits: fires above 500 MW are under-predicted (about 767 MW actual vs 247 MW predicted); not a tool for sizing extreme events.
- Next steps: event-grouped validation, a two-stage model for large fires, richer features, and an XGBoost plus gradient-boosting ensemble.

## Tips
- Rehearse to 5:00. If short on time, trim slide 2.
- Do not read tables. Pick one number per slide.
- Have one answer ready for "why not just use the count?": the count is only known after a fire is seen.