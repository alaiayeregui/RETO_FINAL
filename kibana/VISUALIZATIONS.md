# Kibana Dashboard — 3 Visualisations

Index pattern: `iot_climate_energy*`  
Time field: `date`

## 1. Time series — Energy consumption vs ESIOS PVPC

1. **Analytics → Visualize Library → Create visualization → Lens**
2. Index: `iot_climate_energy`
3. Add two **Line** series on the same chart:
   - **Y-axis**: `average(energy_consumption)` — label: *Energy consumption (CSV)*
   - **Y-axis**: `average(esios_pvpc)` — label: *ESIOS PVPC (indicator 1001)*
4. **X-axis**: `date` (histogram, daily or hourly)
5. Optional split: `country` (top 5 terms)
6. Save as: `energy_consumption_vs_esios_pvpc`

## 2. Heat map — CO₂ emissions by industrial activity

1. **Create visualization → Heat map** (or Lens heatmap)
2. **X-axis**: `industrial_activity_index` (histogram, interval 10)
3. **Y-axis**: `country` (terms, top 15)
4. **Cell value**: `average(co2_emission)`
5. Color: Green–Yellow–Red sequential
6. Save as: `co2_by_industrial_activity_heatmap`

## 3. Alert system — High consumption + high PVPC

Documents are flagged in the pipeline when:

- `energy_consumption` > 90th percentile (`12641.26` MWh approx.)
- `esios_pvpc` >= `PVPC_HIGH_THRESHOLD` (default `100.0` €/MWh — tune in `.env`)

### Alert log table

1. **Create visualization → Data table**
2. Filter: `alert_high_consumption_price: true`
3. Columns: `date`, `country`, `energy_consumption`, `esios_pvpc`, `alert_message`
4. Sort: `date` descending
5. Save as: `high_consumption_price_alerts`

### Dashboard

1. **Analytics → Dashboard → Create dashboard**
2. Add all three visualizations
3. Add a **Metric** panel: count of alerts (`alert_high_consumption_price: true`)
4. Save as: `IoT Climate Energy Pipeline`

### Optional Kibana Alerting rule

1. **Stack Management → Rules → Create rule**
2. Type: Elasticsearch query
3. Index: `iot_climate_energy`
4. Condition: `alert_high_consumption_price` is `true` in the last 10 minutes
5. Action: email or Slack webhook
