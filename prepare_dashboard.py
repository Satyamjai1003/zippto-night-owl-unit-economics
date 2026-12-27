# Step 5a: build the small data file the dashboard reads. Run from the project root.
import pandas as pd

from project_paths import data_file, output_file

o = pd.read_csv(output_file("orders_clean.csv"), parse_dates=["ts_ist"])
o = o[(o["status"] == "DELIVERED") & (o["ts_ist"] < "2026-11-23")].copy()
rider = pd.read_csv(data_file("cost_rider_by_hour.csv")).set_index("hour")["rider_cost_per_order"]
groups = pd.read_csv(data_file("experiment_assignment.csv")).set_index("customer_id")["experiment_group"]

o["hour"] = o["ts_ist"].dt.hour
o["week"] = (o["ts_ist"].dt.normalize() - pd.to_timedelta(o["ts_ist"].dt.dayofweek, unit="D")).dt.date
o["band"] = pd.cut(o["hour"], [-1, 3, 11, 17, 23], labels=["00-04", "04-12", "12-18", "18-24"])
o["group"] = o["customer_id"].map(groups)
o["on_time"] = (o["delivered_minutes"] <= o["promised_minutes"]).astype(int)

# Night store cost (Rs 2300) is shared by that store's orders on that night
night = (o["hour"] < 4) & (o["ts_ist"] >= "2026-09-28")
per_night = o[night].groupby(["store_id", o.loc[night, "ts_ist"].dt.date])["order_id"].transform("size")
o["store_cost"] = 0.0
o.loc[night, "store_cost"] = 2300 / per_night

goods = o["gmv"] - o["discount"]
o["net_revenue"] = 0.22 * goods + o["delivery_fee"]
o["rider_cost"] = o["hour"].map(rider)
o["margin"] = o["net_revenue"] - o["rider_cost"] - 7 - o["store_cost"]
o["margin"] = o["margin"].round(3)

cols = ["customer_id", "city", "store_id", "week", "hour", "band", "group", "gmv", "net_revenue", "rider_cost", "store_cost", "margin", "on_time"]
o[cols].to_csv(output_file("dashboard_data.csv.gz"), index=False)
print("rows:", len(o), "| night margin total:", round(o.loc[night, "margin"].sum()))
