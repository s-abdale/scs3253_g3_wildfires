# Demo Notes

## WHAT THE SITE IS

An interactive dashboard that shows how well our models predict wildfire intensity (maximum Fire Radiative Power, in MW) on test data they never saw. It covers Experiment 2, our baseline model, and Experiment 3, where we add recent fire history. It is not a live model: you cannot type in weather and get a prediction. Everything comes from our saved test predictions and notebook results.

## WHAT IS ON IT

1. The three experiments at a glance. Experiment 1 (year-blocked validation) underfit and was abandoned. Experiment 2 is the baseline: a tuned XGBoost model using today's detection count on a random split, with an R2 of 0.640 on the log scale. Experiment 3 adds previous-days fire history and is tested on future years.

2. Headline results. Experiment 3 best model (PC) 0.671, history-only (P) 0.437, weather-only (W) 0.336, and Experiment 2's XGBoost 0.640.

3. Model comparison chart. You can switch between Experiment 3 (future years or random split) and Experiment 2 (six models), and between different metrics.

4. Fire map. Each dot is a 0.5 degree grid cell with a detected fire on a chosen day, coloured and sized by intensity. You pick the dataset, model, date, and whether to show predicted or actual values. Hovering a dot shows both.

5. Prediction uncertainty. Pick a predicted MW and it shows the range of actual fires among similar predictions (10th percentile, median, 90th percentile).

6. Accuracy by fire size. Average actual versus predicted for each size group, for both Experiment 2 and Experiment 3.

7. Experiment 2 details. Test and cross-validation results, plus how the XGBoost result evolved from Experiment 1 to Experiment 2.

8. Check against the loaded file. Recomputes the scores from the CSV so you can confirm they match the report.

## WHAT TO SAY (about 45 seconds)

"This dashboard shows the predictions from our two main experiments on test data the models never saw. Experiment 2 is our baseline. It uses weather, terrain and today's satellite detection count, and gets an average error of about 22 megawatts, explaining 64 percent of the variation on the log scale. Experiment 3 asks whether a cell's recent fire history can help. On the map, each dot is a grid cell with a detected fire. Colour and size show how intense it is, and hovering compares our prediction with what actually happened. The comparison chart shows the finding: history alone lifts our score from 0.34 to 0.44 on future years, and combining it with today's count gets us to 0.67."

## POINTS TO LAND

- Typical fires are predicted well. Most dots have predicted and actual values close together.
- Large fires are under-predicted. In both experiments, fires over 500 MW average about 770 to 780 MW actual but only about 220 to 250 MW predicted. Hover a big red dot to show it.
- The uncertainty tool is the "so what". Pick a high predicted value and show the wide range. This is why we present ranges rather than single numbers.
- The biggest single driver is today's detection count. History is a smaller, forecast-capable gain.
- Say once: the models estimate how intense a detected fire is. They do not predict whether a fire will start.

## IF SOMEONE ASKS

- "Is this live?" No. It shows saved test predictions, and every number comes from our notebooks.
- "Why do the numbers for Experiment 2 and Experiment 3 differ?" They use different models and different test rows, so compare models within one experiment. The one close comparison is Experiment 3's random-split model C (0.636) against Experiment 2's XGBoost (0.640).
- "Which model should be used?" Where a detection count exists, use XGBoost or PC. Where it does not, use P, with lower accuracy.
- "Can I enter my own conditions?" Not on this site. The interactive entry form is in the notebook demo.
- "Why not just use the count?" The count is only known after a fire has been seen, so it cannot be used to forecast.