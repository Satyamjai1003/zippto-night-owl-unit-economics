# Step 1: clean the Zippto orders. Run from the project root.
import pandas as pd

from project_paths import data_file, output_file

orders = pd.read_csv(data_file("orders.csv"))
stores = pd.read_csv(data_file("stores.csv"))
print("1. raw rows:", len(orders))

# 2. One time zone. Times ending in Z are UTC; the rest are already IST.
is_utc = orders["created_at"].str.endswith("Z")
text = orders["created_at"].str.replace("T", " ").str.replace("Z", "")
orders["ts_ist"] = pd.to_datetime(text)
orders.loc[is_utc, "ts_ist"] += pd.Timedelta(hours=5, minutes=30)

# 3. Keep one row per order_id (the app copy if both systems have it).
orders = orders.sort_values("source_system").drop_duplicates("order_id")
print("3. after removing duplicates:", len(orders))

# 4. Remove test orders.
orders = orders[~orders["is_test"]]
print("4. after removing test orders:", len(orders))

# 5. Fix city names using the store list.
orders["city"] = orders["store_id"].map(stores.set_index("store_id")["city"])

# 6. Subtract each refund from its original order, then drop the refund rows.
is_refund = orders["status"] == "REFUNDED"
refunds = orders[is_refund]
original_id = refunds["order_id"].str.replace("-R", "")
refund_total = -refunds.groupby(original_id)["gmv"].sum()

clean = orders[~is_refund].copy()
clean["refund_amt"] = clean["order_id"].map(refund_total).fillna(0)
print("6. clean orders:", len(clean))

clean.to_csv(output_file("orders_clean.csv"), index=False)
