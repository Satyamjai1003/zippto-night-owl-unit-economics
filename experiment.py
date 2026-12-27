# Step 3: free delivery vs control. Run from the project root after clean_pandas.py.
import numpy as np
import pandas as pd
from scipy import stats

from project_paths import data_file, output_file

orders = pd.read_csv(output_file("orders_clean.csv"), parse_dates=["ts_ist"])
groups = pd.read_csv(data_file("experiment_assignment.csv"))
customers = pd.read_csv(data_file("customers.csv"), parse_dates=["signup_date"])
rider = pd.read_csv(data_file("cost_rider_by_hour.csv")).set_index("hour")["rider_cost_per_order"]

start, end = pd.Timestamp("2026-09-28"), pd.Timestamp("2026-11-23")
d = orders[(orders["status"] == "DELIVERED") & (orders["ts_ist"] < end)].copy()
hour = d["ts_ist"].dt.hour
goods = d["gmv"] - d["discount"]
d["margin"] = 0.22 * goods + d["delivery_fee"] - hour.map(rider) - 7  # before store cost
d["night"] = hour < 4
post, pre = d[d["ts_ist"] >= start], d[d["ts_ist"] < start]
night, day = post[post["night"]], post[~post["night"]]

# One row per assigned customer, including those who never ordered
c = groups.merge(customers, on="customer_id").set_index("customer_id")
def add(name, series):
    c[name] = series.reindex(c.index).fillna(0)
add("night_orders", night.groupby("customer_id").size())
add("night_gmv", night.groupby("customer_id")["gmv"].sum())
add("night_margin", night.groupby("customer_id")["margin"].sum())
add("day_orders", day.groupby("customer_id").size())
add("total_margin", post.groupby("customer_id")["margin"].sum())
add("pre_orders", pre.groupby("customer_id").size())
add("pre_gmv", pre.groupby("customer_id")["gmv"].sum())
c["converted"] = (c["night_orders"] > 0).astype(float)

ctl, trt = c[c["experiment_group"] == "control"], c[c["experiment_group"] == "free_delivery"]

# 1. Randomisation checks (a p-value above 0.05 means no sign of imbalance)
print("RANDOMISATION")
print(f"  group sizes {len(ctl)} vs {len(trt)}, p = {stats.chisquare([len(ctl), len(trt)]).pvalue:.3f}")
print(f"  city mix p = {stats.chi2_contingency(pd.crosstab(c['experiment_group'], c['city'])).pvalue:.3f}")
for col in ["pre_orders", "pre_gmv"]:
    print(f"  {col}: {ctl[col].mean():.2f} vs {trt[col].mean():.2f}, p = {stats.ttest_ind(ctl[col], trt[col], equal_var=False).pvalue:.3f}")
p = stats.mannwhitneyu(ctl["signup_date"].astype("int64"), trt["signup_date"].astype("int64")).pvalue
print(f"  signup date p = {p:.3f}")

# 2. Effects, with 95% intervals from resampling customers
rng = np.random.default_rng(42)
names = ["converted", "night_orders", "night_gmv", "night_margin", "day_orders", "total_margin"]
def boot(g, reps=2000):
    values = g[names].to_numpy()
    return np.array([values[rng.integers(0, len(g), len(g))].mean(axis=0) for _ in range(reps)])
def metrics(m):  # m: rows of means, in the order of names
    t = pd.DataFrame(np.atleast_2d(m), columns=names)
    return pd.DataFrame({
        "night conversion %": 100 * t["converted"],
        "night orders per customer": t["night_orders"],
        "night AOV": t["night_gmv"] / t["night_orders"],
        "margin per night order": t["night_margin"] / t["night_orders"],
        "night margin per customer": t["night_margin"],
        "day orders per customer": t["day_orders"],
        "total margin per customer": t["total_margin"],
    })
a, b = metrics(ctl[names].mean().to_numpy()).iloc[0], metrics(trt[names].mean().to_numpy()).iloc[0]
diff = metrics(boot(trt)) - metrics(boot(ctl))
res = pd.DataFrame({"control": a, "free_delivery": b, "difference": b - a,
                    "low_95": diff.quantile(0.025), "high_95": diff.quantile(0.975)})
res["lift_%"] = 100 * res["difference"] / res["control"]
res["p_value"] = [2 * min(((diff[m] <= 0).sum() + 1), ((diff[m] >= 0).sum() + 1)) / (len(diff) + 1) for m in res.index]
res["p_value"] = res["p_value"].clip(upper=1)
print("\nEFFECTS")
print(res.round(4).to_string())
res.to_csv(output_file("experiment_results.csv"))

# 3. Novelty: is the lift fading week by week?
night = night.assign(week=(night["ts_ist"] - start).dt.days // 7 + 1)
rows = []
for week, w in night.groupby("week"):
    n = w.groupby("customer_id").size().reindex(c.index).fillna(0)
    x, y = n[ctl.index], n[trt.index]
    se = np.sqrt(x.var() / len(x) + y.var() / len(y))
    rows.append([week, x.mean(), y.mean(), y.mean() - x.mean(), y.mean() - x.mean() - 1.96 * se,
                 y.mean() - x.mean() + 1.96 * se, 100 * (y.mean() / x.mean() - 1), se])
wk = pd.DataFrame(rows, columns=["week", "control", "free", "difference", "low_95", "high_95", "lift_%", "se"])
print("\nWEEKLY NIGHT ORDERS PER CUSTOMER")
print(wk.drop(columns="se").round(4).to_string(index=False))
wk.to_csv(output_file("experiment_weekly.csv"), index=False)
fit = stats.linregress(wk["week"], wk["lift_%"])
print(f"  trend in lift: {fit.slope:.2f} points per week, p = {fit.pvalue:.3f}")
