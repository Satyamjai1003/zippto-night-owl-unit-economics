# Step 6: store scenarios and 4-week night forecast. Run from the project root.
import numpy as np
import pandas as pd

from project_paths import data_file, output_file

o = pd.read_csv(output_file("orders_clean.csv"), parse_dates=["ts_ist"])
rider = pd.read_csv(data_file("cost_rider_by_hour.csv")).set_index("hour")["rider_cost_per_order"]
night = o[(o["ts_ist"] >= "2026-09-28") & (o["ts_ist"] < "2026-11-23") & (o["ts_ist"].dt.hour < 4)].copy()

# 1. Scenarios: keep fewer stores per city. What share of orders must be retained to break even?
d = night[night["status"] == "DELIVERED"].copy()
goods = d["gmv"] - d["discount"]
d["margin"] = 0.22 * goods + d["delivery_fee"] - d["ts_ist"].dt.hour.map(rider) - 7
rows = []
for city, g in d.groupby("city"):
    for kept in [4, 3, 2, 1]:
        cost = kept * 2300 * 56
        need = cost / g["margin"].sum()
        row = {"city": city, "stores_kept": kept, "retention_needed_%": round(100 * need, 1),
               "orders_per_store_night": round(min(need, 1) * len(g) / (kept * 56), 1)}
        for share in [0.6, 0.8, 1.0]:
            row[f"profit_if_{int(share*100)}%_kept"] = round(share * g["margin"].sum() - cost)
        rows.append(row)
s = pd.DataFrame(rows)
print(s.to_string(index=False))
s.to_csv(output_file("store_scenarios.csv"), index=False)

# 2. Forecast: average of the last 4 same weekdays, by city (all placed orders)
daily = night.groupby([night["ts_ist"].dt.normalize(), "city"]).size().unstack()
def forecast(history, days):
    recent = history.tail(28)
    by_weekday = recent.groupby(recent.index.dayofweek).mean()
    out = by_weekday.loc[days.dayofweek]
    out.index = days
    return out

# Test: forecast the last 14 days using only earlier data
train, test = daily.iloc[:-14], daily.iloc[-14:]
pred = forecast(train, test.index)
error = (pred - test).abs().sum() / test.sum()
flat = pd.DataFrame([train.tail(7).mean()] * 14, index=test.index)
base = (flat - test).abs().sum() / test.sum()
print("\nTEST ON LAST 14 DAYS (average % error per day)")
print(pd.DataFrame({"weekday_method": 100 * error, "flat_last_week": 100 * base}).round(1).to_string())

# Forecast 28 days; the range comes from the weekly errors seen in the test
future = pd.date_range(daily.index.max() + pd.Timedelta(days=1), periods=28)
f = forecast(daily, future)
week = np.arange(28) // 7 + 1
total = f.groupby(week).sum()
ratio = (test.groupby(np.arange(14) // 7).sum() / pred.groupby(np.arange(14) // 7).sum() - 1).abs().max()
result = pd.concat({"forecast": total, "low": total * (1 - ratio), "high": total * (1 + ratio)}, axis=1).round()
result = result.stack(level=1).rename_axis(["week", "city"]).reset_index()
print(f"\nFORECAST from {future[0].date()} to {future[-1].date()} (night orders per week)")
print(result.to_string(index=False))
result.to_csv(output_file("night_forecast.csv"), index=False)
