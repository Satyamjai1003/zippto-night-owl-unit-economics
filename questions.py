# The 12 official business questions, answered in SQL (DuckDB).
# Run from the project root after clean_pandas.py.
import duckdb
import pandas as pd

from project_paths import data_file, duckdb_path, output_file

con = duckdb.connect()
con.execute(f"""
CREATE VIEW raw AS SELECT * FROM read_csv('{duckdb_path(data_file("orders.csv"))}', types={{'created_at':'VARCHAR'}});
CREATE VIEW stores AS SELECT * FROM read_csv_auto('{duckdb_path(data_file("stores.csv"))}');
CREATE VIEW exp AS SELECT * FROM read_csv_auto('{duckdb_path(data_file("experiment_assignment.csv"))}');
CREATE VIEW rider AS SELECT * FROM read_csv_auto('{duckdb_path(data_file("cost_rider_by_hour.csv"))}');

-- cleaned delivered orders, with night/day and period
CREATE VIEW d AS
SELECT *, hour(ts_ist) AS hr,
       CASE WHEN hour(ts_ist) < 4 THEN 'night' ELSE 'day' END AS daypart,
       ts_ist >= TIMESTAMP '2026-09-28' AS since_launch
FROM read_csv_auto('{duckdb_path(output_file("orders_clean.csv"))}') WHERE status = 'DELIVERED';

-- since launch, with contribution margin before store cost (cost_sheet.json formula)
CREATE VIEW s AS
SELECT d.*, 0.22 * (gmv - discount) + delivery_fee AS net_revenue,
       0.22 * (gmv - discount) + delivery_fee - r.rider_cost_per_order - 7 AS before_store
FROM d JOIN rider r ON r.hour = d.hr WHERE since_launch;

-- night store cost: every night store, every night since launch, even with no orders
CREATE VIEW cost AS
SELECT st.city, count(*) * n.nights * 2300 AS store_cost
FROM stores st, (SELECT count(*) AS nights FROM generate_series(DATE '2026-09-28',
     (SELECT max(CAST(ts_ist AS DATE)) FROM d), INTERVAL 1 DAY)) n
WHERE st.night_enabled GROUP BY st.city, n.nights;
""")

questions = {
"Q1 Delivered orders after cleaning, all 16 weeks":
"SELECT count(*) AS delivered_orders FROM d",

"Q2 Net GMV (GMV minus refunds) by city since launch, ranked":
"""SELECT rank() OVER (ORDER BY sum(gmv - refund_amt) DESC) AS rank, city,
       round(sum(gmv - refund_amt)) AS net_gmv
FROM s GROUP BY city ORDER BY rank""",

"Q3 Night share of orders since launch (%)":
"SELECT round(100.0 * count(*) FILTER (WHERE daypart = 'night') / count(*), 2) AS night_share_pct FROM s",

"Q4 Average order value (GMV), night and day, since launch":
"SELECT daypart, round(avg(gmv), 2) AS aov FROM s GROUP BY daypart ORDER BY daypart DESC",

"Q5 On-time % (delivered within promised minutes), night and day":
"""SELECT daypart, round(100.0 * avg(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END), 2) AS on_time_pct
FROM s GROUP BY daypart ORDER BY daypart DESC""",

"Q6 Contribution margin per order, night and day, since launch":
"""SELECT daypart, count(*) AS orders, round(avg(net_revenue), 2) AS net_revenue,
       round(avg(before_store), 2) AS before_store_cost,
       round((sum(before_store) - CASE WHEN daypart = 'night' THEN (SELECT sum(store_cost) FROM cost) ELSE 0 END) / count(*), 2) AS contribution_margin
FROM s GROUP BY daypart ORDER BY daypart DESC""",

"Q7 City with the most negative margin per night order":
"""SELECT s.city, count(*) AS night_orders,
       round((sum(before_store) - max(c.store_cost)) / count(*), 2) AS margin_per_night_order
FROM s JOIN cost c ON c.city = s.city WHERE daypart = 'night'
GROUP BY s.city ORDER BY margin_per_night_order LIMIT 1""",

"Q8 Night repeat rate: % of night customers with 2+ night orders since launch":
"""WITH c AS (SELECT customer_id, count(*) AS n FROM s WHERE daypart = 'night' GROUP BY customer_id)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n >= 2) AS repeaters,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct FROM c""",

"Q9 Refund rate (refunded GMV as % of GMV), night and day, since launch":
"""SELECT daypart, round(sum(refund_amt)) AS refunded_gmv, round(sum(gmv)) AS gmv,
       round(100.0 * sum(refund_amt) / sum(gmv), 2) AS refund_rate_pct
FROM s GROUP BY daypart ORDER BY daypart DESC""",

"Q10 Duplicate order rows removed":
"SELECT count(*) - count(DISTINCT order_id) AS duplicate_rows_removed FROM raw",

"Q11 Raw rows with UTC timestamps":
"SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z'",

"Q12 Night orders per assigned user by experiment group, and % lift":
"""WITH c AS (SELECT e.experiment_group, count(s.order_id) AS n
  FROM exp e LEFT JOIN s ON s.customer_id = e.customer_id AND s.daypart = 'night'
  GROUP BY e.customer_id, e.experiment_group),
g AS (SELECT experiment_group, count(*) AS users, sum(n) AS night_orders, round(avg(n), 4) AS per_user
      FROM c GROUP BY experiment_group)
SELECT *, round(100 * (per_user / (SELECT per_user FROM g WHERE experiment_group = 'control') - 1), 2) AS lift_pct
FROM g ORDER BY experiment_group""",
}

rows = []
pd.set_option("display.width", 160)
for title, sql in questions.items():
    result = con.execute(sql).df()
    print(f"\n{title}\n{result.to_string(index=False)}")
    rows.append({"question": title, "answer": result.to_csv(index=False).strip(), "query": sql.strip()})
pd.DataFrame(rows).to_csv(output_file("answer_table.csv"), index=False)
