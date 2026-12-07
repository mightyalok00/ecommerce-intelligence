# Prospective forecast pilot

Use this workflow to measure forecast accuracy as sales arrive. It records the released LSTM, the frozen high-volume challenger, and the four-week average for the same eligible products at horizons one through eight. It leaves the released forecast in service.

## Capture before observing outcomes

Export authorized weekly sales with columns `StockCode`, `week_start`, and `units_sold`. Use Monday week starts and include at least four closed, consecutive weeks per product through the forecast origin. Record zero only when the product was observed and sold zero units. Keep the history export and forecast snapshots in access-controlled storage outside the repository.

On each target Monday in UTC, capture forecasts using the previous Monday as the origin. Use a fresh filename per origin and keep the original snapshots in append-only or versioned storage. The command rejects histories that extend past the origin and refuses to overwrite an existing snapshot. Its timestamp comes from the host clock.

```powershell
python -m scripts.shadow_forecast log closed_weekly_sales.csv --origin YYYY-MM-DD --output pilot/forecast-YYYY-MM-DD.json
```

## Score as actuals arrive

Supply closed-week actuals in the same CSV format and pass the saved snapshots as separate arguments. The command scores the logged values on identical product, origin, and target keys. Missing actuals remain unscored. It reports pending actuals, paired MAE and RMSE, and the accuracy gates. Full horizon evaluation requires at least two scored origins at horizon eight, which takes at least nine assessment weeks.

```powershell
python -m scripts.shadow_forecast score actual_weekly_sales.csv pilot/forecast-origin1.json pilot/forecast-origin2.json
```

Use the same data definitions and preselect a pilot period before reviewing outcomes. Score each candidate version separately. A passing report supports review under the [promotion gates](forecast_promotion.md). The command does not promote any model.

## Measure replenishment impact

Shadow scores establish forecasting performance. To measure decisions, register the inventory policy, comparison period, eligible products and assignment before changing replenishment. A simple pilot compares the incumbent planning process with a challenger-assisted process on comparable product groups, with assignment balanced by sales volume and lead time. Keep a rollback path to the incumbent policy.

| Capture | Purpose |
| --- | --- |
| Starting stock, in-transit quantities, receipts, and ending stock | Distinguish low sales from restricted availability |
| Purchase orders, expected and actual lead times, and any human overrides | Identify the policy and fulfillment delays behind the outcome |
| Stockout days and average available inventory per product-week | Compare service and inventory jointly |
| Demand or missed sales when independently observed | Quantify outcomes beyond recorded sales |

Report both service and inventory outcomes by group and period. Exclude or separately report weeks with incomplete inventory records. The archived UCI snapshot does not contain the required future sales or inventory records, so the replenishment outcome remains unmeasured.
