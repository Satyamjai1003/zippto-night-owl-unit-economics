# Supporting queries (working questions used in the report). Run from the project root after clean_pandas.py.
import duckdb
import pandas as pd

from project_paths import data_file, duckdb_path, output_file

con = duckdb.connect()
con.execute(f"""
CREATE VIEW o AS
SELECT *, hour(ts_ist) AS hr,
       CASE WHEN hour(ts_ist) < 4 THEN 'night' ELSE 'day' END AS daypart,
       CASE WHEN ts_ist >= TIMESTAMP '2026-09-28' THEN 'post' ELSE 'pre' END AS period
FROM read_csv_auto('{duckdb_path(output_file("orders_clean.csv"))}')
WHERE ts_ist < TIMESTAMP '2026-11-23';

CREATE VIEW stores AS SELECT * FROM read_csv_auto('{duckdb_path(data_file("stores.csv"))}');
CREATE VIEW rider AS SELECT * FROM read_csv_auto('{duckdb_path(data_file("cost_rider_by_hour.csv"))}');
CREATE VIEW exp AS SELECT * FROM read_csv_auto('{duckdb_path(data_file("experiment_assignment.csv"))}');

-- delivered orders after launch, with margin (store cost: Rs 2300 x 56 nights per night store)
CREATE VIEW m AS
WITH a AS (
  SELECT o.*, CASE WHEN o.hr < 4 THEN '00-04' WHEN o.hr < 12 THEN '04-12'
                   WHEN o.hr < 18 THEN '12-18' ELSE '18-24' END AS band,
         0.22 * (gmv - discount) + delivery_fee
           - r.rider_cost_per_order - 7 AS before_store
  FROM o JOIN rider r ON r.hour = o.hr
  WHERE status = 'DELIVERED' AND period = 'post'),
s AS (SELECT city, count(*) * 2300 * 56 AS store_cost FROM stores WHERE night_enabled GROUP BY city),
n AS (SELECT city, count(*) AS night_orders FROM a WHERE daypart = 'night' GROUP BY city)
SELECT a.*, before_store - CASE WHEN daypart = 'night' THEN s.store_cost / n.night_orders ELSE 0 END AS margin
FROM a JOIN s USING (city) JOIN n USING (city);
""")

questions = {
"Q1 Orders and GMV before and after launch": """
SELECT period, count(*) AS orders, round(sum(gmv)) AS gmv
FROM o WHERE status='DELIVERED' GROUP BY period ORDER BY period DESC""",
"Q2 Night share of orders and GMV after launch, by city": """
SELECT city, round(100.0*count(*) FILTER (WHERE daypart='night')/count(*),1) AS night_orders_pct,
       round(100.0*sum(gmv) FILTER (WHERE daypart='night')/sum(gmv),1) AS night_gmv_pct
FROM m GROUP BY city ORDER BY city""",
"Q3 AOV night and day, by city": """
SELECT city, round(avg(gmv) FILTER (WHERE daypart='night'),1) AS night_aov,
       round(avg(gmv) FILTER (WHERE daypart='day'),1) AS day_aov
FROM m GROUP BY city ORDER BY city""",
"Q4 Margin per order by hour band and city": """
SELECT city, band, count(*) AS orders, round(avg(before_store),2) AS before_store, round(avg(margin),2) AS after_store
FROM m GROUP BY city, band ORDER BY city, band""",
"Q5 Total night profit over 8 weeks": """
SELECT count(*) AS night_orders, round(sum(margin)) AS night_profit FROM m WHERE daypart='night'""",
"Q6 Night profit by store, worst first": """
SELECT store_id, city, count(*) AS orders, round(count(*)/56.0,1) AS per_night,
       round(sum(before_store) - 2300*56) AS profit
FROM m WHERE daypart='night' GROUP BY store_id, city ORDER BY profit""",
"Q7 On-time % and delivery minutes, night and day": """
SELECT daypart, round(100*avg(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END),1) AS on_time_pct,
       round(avg(delivered_minutes),2) AS avg_minutes
FROM m GROUP BY daypart""",
"Q8 Cancellation and refund rates after launch": """
SELECT daypart, round(100*avg(CASE WHEN status='CANCELLED' THEN 1 ELSE 0 END),2) AS cancel_pct,
       round(100.0*count(*) FILTER (WHERE refund_amt>0)/count(*) FILTER (WHERE status='DELIVERED'),2) AS refunded_pct
FROM o WHERE period='post' GROUP BY daypart""",
"Q9 Cost of promo codes (delivered, 16 weeks)": """
SELECT promo_code, count(*) AS orders, round(sum(discount)) AS discount_given,
       round(0.22*sum(discount)) AS margin_cost
FROM o WHERE status='DELIVERED' AND promo_code IS NOT NULL GROUP BY promo_code""",
"Q10 Night conversion, frequency and AOV by experiment group": """
WITH c AS (SELECT e.customer_id, e.experiment_group, count(m.order_id) AS n, sum(m.gmv) AS gmv
  FROM exp e LEFT JOIN m ON m.customer_id=e.customer_id AND m.daypart='night' GROUP BY ALL)
SELECT experiment_group, round(100*avg(CASE WHEN n>0 THEN 1 ELSE 0 END),2) AS conversion_pct,
       round(avg(n),4) AS orders_per_customer, round(sum(gmv)/sum(n),1) AS aov
FROM c GROUP BY experiment_group ORDER BY experiment_group""",
"Q11 Margin per assigned customer before store cost": """
SELECT experiment_group,
       round(sum(before_store) FILTER (WHERE daypart='night')/count(DISTINCT e.customer_id),2) AS night_margin,
       round(sum(before_store)/count(DISTINCT e.customer_id),2) AS total_margin
FROM exp e LEFT JOIN m USING (customer_id) GROUP BY experiment_group ORDER BY experiment_group""",
"Q12 Day orders per customer, night users vs others, 8 weeks before and after": """
WITH c AS (SELECT customer_id,
    count(*) FILTER (WHERE daypart='night' AND period='post') AS night_post,
    count(*) FILTER (WHERE daypart='day' AND period='pre') AS day_pre,
    count(*) FILTER (WHERE daypart='day' AND period='post') AS day_post
  FROM o WHERE status='DELIVERED' GROUP BY customer_id),
a AS (SELECT e.customer_id, coalesce(night_post,0)>0 AS night_user,
    coalesce(day_pre,0) AS day_pre, coalesce(day_post,0) AS day_post
  FROM exp e LEFT JOIN c USING (customer_id))
SELECT night_user, count(*) AS customers, round(avg(day_pre),3) AS day_before,
       round(avg(day_post),3) AS day_after, round(avg(day_post-day_pre),3) AS change
FROM a GROUP BY night_user ORDER BY night_user""",
}

rows = []
pd.set_option("display.width", 150)
for title, sql in questions.items():
    result = con.execute(sql).df()
    print(f"\n{title}\n{result.to_string(index=False)}")
    rows.append({"question": title, "answer": result.to_csv(index=False).strip(), "query": sql.strip()})
pd.DataFrame(rows).to_csv(output_file("supporting_answers.csv"), index=False)
