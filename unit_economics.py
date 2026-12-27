# Step 2: unit economics. Run from the project root after clean_pandas.py.
import json
import pandas as pd

from project_paths import data_file, output_file

orders = pd.read_csv(output_file("orders_clean.csv"), parse_dates=["ts_ist"])
rider = pd.read_csv(data_file("cost_rider_by_hour.csv")).set_index("hour")["rider_cost_per_order"]
stores = pd.read_csv(data_file("stores.csv"))
with data_file("cost_sheet.json").open(encoding="utf-8") as cost_file:
    cost = json.load(cost_file)

# 1. Delivered orders in the 8 weeks after launch
start, end = pd.Timestamp("2026-09-28"), pd.Timestamp("2026-11-23")
df = orders[(orders["status"] == "DELIVERED") & (orders["ts_ist"] >= start) & (orders["ts_ist"] < end)].copy()

# 2. Margin build-up for each order
hour = df["ts_ist"].dt.hour
df["band"] = pd.cut(hour, [-1, 3, 11, 17, 23], labels=["1 Night 00-04", "2 Morning 04-12", "3 Afternoon 12-18", "4 Evening 18-24"])
goods = df["gmv"] - df["discount"]  # cost sheet: refunds are not part of net revenue
df["net_revenue"] = cost["gross_margin_on_goods"] * goods + df["delivery_fee"]
df["rider_cost"] = hour.map(rider)
df["packaging"] = cost["packaging_cost_per_order"]

# 3. Night store cost: every night-enabled store, every night since launch
night = df["band"] == "1 Night 00-04"
nights = (end - start).days
night_stores = stores[stores["night_enabled"]]
city_store_cost = night_stores.groupby("city").size() * nights * cost["night_store_cost_per_store_per_night_inr"]
city_night_orders = df[night].groupby("city").size()
df["store_cost"] = 0.0
df.loc[night, "store_cost"] = df.loc[night, "city"].map(city_store_cost / city_night_orders)

df["margin_before_store"] = df["net_revenue"] - df["rider_cost"] - df["packaging"]
df["margin"] = df["margin_before_store"] - df["store_cost"]

cols = ["gmv", "net_revenue", "rider_cost", "packaging", "store_cost", "margin_before_store", "margin"]
def summary(keys):
    g = df.groupby(keys, observed=True)
    out = g[cols].mean().round(2)
    out.insert(0, "orders", g.size())
    out["total_margin"] = g["margin"].sum().round(0)
    return out

by_band, by_city = summary("band"), summary(["city", "band"])
print(by_band.T.to_string())
print()
print(by_city[["orders", "margin_before_store", "store_cost", "margin", "total_margin"]].to_string())
by_band.to_csv(output_file("margin_by_band.csv"))
by_city.to_csv(output_file("margin_by_city_band.csv"))

# 4. Break-even: orders per store per night needed to pay the store cost
n = df[night]
needed = cost["night_store_cost_per_store_per_night_inr"] / n["margin_before_store"].mean()
actual = len(n) / (len(night_stores) * nights)
print(f"\nNight orders per store per night: needed {needed:.1f}, actual {actual:.1f}")

per_store = n.groupby("store_id")["margin_before_store"].agg(["size", "sum"])
per_store["profit"] = per_store["sum"] - nights * cost["night_store_cost_per_store_per_night_inr"]
per_store = per_store.sort_values("profit")
per_store.to_csv(output_file("night_profit_by_store.csv"))
print(f"Night stores that lose money: {(per_store['profit'] < 0).sum()} of {len(per_store)}")
print(f"Total night profit after store cost: Rs {per_store['profit'].sum():,.0f}")

# 5. Sensitivity: charge refunds against margin
refund = n["refund_amt"].mean()
print(f"Night margin per order if refunds also reduce GMV (22% of refund lost): {n['margin'].mean() - 0.22 * refund:.2f}")
print(f"Night margin per order if the whole refund is a cost: {n['margin'].mean() - refund:.2f}")
