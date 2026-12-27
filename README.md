# Zippto Night Owl: are late-night orders making or losing money?

Data Analyst (Gen AI) assignment, India AI Open Round 2. A full analysis of Zippto's midnight-to-4 AM delivery launch: data cleaning, unit economics, a randomised free-delivery experiment, the 12 business questions, a CFO memo and an interactive dashboard.

| Deliverable | Link |
| --- | --- |
| Live dashboard (Streamlit) | [Open the live dashboard](https://zippto-night-owl-unit-economics.streamlit.app/) |
| Analysis report | [Assignment report (PDF)](reports/Assignment_Report.pdf) |
| CFO memo (1 page) | [CFO memo (PDF)](reports/cfo_memo.pdf) |

## 1. The answer in 30 seconds

**Night orders lose money once the night stores are paid for.** Each delivered night order earns about ₹48.71 after rider and packaging cost, but carries ₹70.23 of store cost, so the contribution margin is **−₹21.52 per order**, or **−₹6.32 lakh** over the 8 weeks since launch.

| | Result |
| --- | --- |
| Night margin per order (after store cost) | **−₹21.52** (day: +₹97.17) |
| Total night result, 28 Sep to 22 Nov | **−₹6,31,513** |
| Orders per night store per night | 32.7 actual, 47.2 needed to break even |
| Night stores that lose money | 15 of 16 |
| Free delivery vs control | +14.9% night orders, but **−₹12.48** night margin per customer and −₹7.47 total margin per customer |
| Novelty effect | The free-delivery lift fell from +37% in week 1 to 0% in week 8 |

**Recommendation:** end the free night delivery waiver, pilot one night store instead of four in Gurugram and Hyderabad for 2 to 4 weeks, and do not expand night delivery until the pilot is reviewed. Full reasoning is in the CFO memo.

## 2. The problem

Zippto, a 10-minute grocery app, launched 00:00 to 04:00 IST delivery in 4 cities (Bengaluru, Mumbai, Gurugram, Hyderabad) on **28 September 2026**, and waived the night delivery fee for a random half of customers. The CFO believes nights burn cash. Growth believes they build a habit. This project tests both claims with data.

## 3. Requirement checklist

| Requirement | Where to find it |
| --- | --- |
| **M1** Data quality: issues, rows affected, fixes, counts before and after | Section 7 below; report section M1; `clean_pandas.py` |
| **M2** Unit economics by hour band and city | Section 8; `unit_economics.py`; `margin_by_band.csv`, `margin_by_city_band.csv`; dashboard tab *Unit economics* |
| **M3** The 12 questions with queries | Section 9; `questions.py` (SQL); `answer_table.csv` |
| **M4** Experiment readout | Section 10; `experiment.py`; `experiment_results.csv`, `experiment_weekly.csv`; dashboard tab *Experiment* |
| **M5** Dashboard with filters and drill-down | Section 11; `app.py`; live link above |
| **M6** CFO memo, 1 page | `reports/cfo_memo.pdf` |
| **M7** AI judgment | Section 15; `AI_LOG.md` |
| **Bonus** Do night users order more by day? | Report, Bonus section; `supporting_queries.py` (the day-orders query) |
| **Bonus** 4-week night demand forecast | `scenarios_forecast.py`; `night_forecast.csv`; dashboard tab *Forecast* |
| **Bonus** Store closure scenarios | `scenarios_forecast.py`; `store_scenarios.csv`; dashboard tab *Store scenarios* |
| **Bonus** "Ask the data" chat | `ask_data.py`; dashboard tab *Ask the data* |

## 4. Repository layout

```
.
├── README.md                  this file
├── AI_LOG.md                  where AI helped, how it was checked, where it was wrong (M7)
├── requirements.txt           packages for the deployed dashboard
├── .streamlit/config.toml     dashboard theme (optional)
│
├── project_paths.py           shared source-data and output paths
├── Data_and_Problem_Statement/
│   ├── README.md              source data and assignment notes
│   ├── questions.md           business questions and definitions
│   ├── cost_sheet.json        unit-cost assumptions
│   ├── cost_rider_by_hour.csv rider costs by hour
│   ├── dashboard_data.csv     prepared dashboard export (approved for deployment)
│   └── downloaded source data (kept locally, excluded from Git)
│
├── clean_pandas.py            step 1  cleaning, writes orders_clean.csv
├── questions.py               step 2  the 12 official questions in SQL, writes answer_table.csv
├── unit_economics.py          step 3  margin build-up by hour band and city
├── experiment.py              step 4  free delivery vs control
├── scenarios_forecast.py      step 5  store scenarios and 4-week night forecast
├── supporting_queries.py      extra queries quoted in the report
├── prepare_dashboard.py       step 6  builds dashboard_data.csv.gz
├── app.py                     step 7  Streamlit dashboard
├── ask_data.py                bonus   plain-English question answering used by the dashboard chat tab
├── answer_table.csv           the 12 answers with their queries
├── margin_by_band.csv         unit economics by hour band
├── margin_by_city_band.csv    unit economics by city and hour band
├── night_profit_by_store.csv  night profit per store
├── experiment_results.csv     experiment effects with 95% intervals
├── experiment_weekly.csv      weekly lift (novelty check)
├── store_scenarios.csv        store closure what-ifs
├── night_forecast.csv         4-week forecast
├── supporting_answers.csv     output of supporting_queries.py
├── dashboard_data.csv.gz      optional compressed local dashboard export
│
└── reports/
    ├── Assignment_Report.pdf  full report
    └── cfo_memo.pdf           one-page memo
```

## 5. Data

The raw source dataset is **not included** in this public repo. Download it from the assignment page (v1.1 zip: `https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip`) and extract it into `Data_and_Problem_Statement/`. Raw source files remain ignored by Git. The prepared `dashboard_data.csv` export is included for the public Streamlit deployment.

| File in `Data_and_Problem_Statement/` | Contents |
| --- | --- |
| `orders.csv` | 340,249 raw order rows, 3 Aug to 22 Nov 2026, with promo codes, fees, delivery minutes and refunds |
| `customers.csv`, `stores.csv`, `riders.csv` | Dimension tables |
| `experiment_assignment.csv` | `free_delivery` or `control` for each of 42,000 customers |
| `cost_sheet.json` | 22% gross margin on goods, ₹7 packaging, ₹2,300 per night store per night |
| `cost_rider_by_hour.csv` | Rider cost per order for each hour |
| `questions.md` | The 12 business questions and their definitions |

There are no order-item or standalone promo tables: promo codes are inside `orders.csv`.

## 6. How to run it

**Requirements:** Python 3.10 or newer.

```bash
python -m pip install pandas numpy scipy duckdb streamlit plotly
```

Keep source data in `Data_and_Problem_Statement/` and scripts in the project root. Run these commands from the project root; generated outputs are written there:

| Step | Command | Check this |
| --- | --- | --- |
| 1 | `python clean_pandas.py` | Last line says `6. clean orders: 325642` |
| 2 | `python questions.py` | Q1 is 316981 and Q12 lift is 14.86 |
| 3 | `python unit_economics.py` | Total night profit `Rs -631,513` |
| 4 | `python experiment.py` | Night orders per customer 0.6501 vs 0.7467 |
| 5 | `python scenarios_forecast.py` | Writes `store_scenarios.csv` and `night_forecast.csv` |
| 6 | `python prepare_dashboard.py` | `rows: 316981 | night margin total: -631514` |
| 7 | `python -m streamlit run app.py` | Opens the dashboard at `http://localhost:8501` |

`supporting_queries.py` can be run after step 1 if you want the extra queries. The small difference of ₹1 between steps 3 and 6 is rounding in how the dashboard shares each store-night's cost.

## 7. Data quality (M1)

| Issue | Rows affected | Fix | Rows before → after |
| --- | --- | --- | --- |
| UTC and IST timestamps mixed (`source_system = legacy_pos` ends in `Z`) | 102,224 | Added 5 hours 30 minutes to UTC rows | 340,249 → 340,249 |
| Duplicate orders | 3,702 (1,133 exact copies, 2,569 across app and POS) | One row per `order_id` | 340,249 → 336,547 |
| Test orders (`C_TEST_QA`, GMV ₹1) | 900 | Removed | 336,547 → 335,647 |
| City spelled 13 ways | 102,359 raw rows | City taken from `stores.csv` | No change |
| Refunds as negative rows (`-R` order IDs) | 10,005 | Netted against the original order | 335,647 → 325,642 |

**Result:** 325,642 orders, of which 316,981 are delivered and 8,661 cancelled.

Two points matter for the midnight window:
- Times must be put in IST **before** deciding what is a night order.
- Each refund is stamped about 6 hours after its original order. Left as a separate row, 1,461 refunds would appear as night orders before launch, when there were none.

## 8. Unit economics (M2)

**Definitions** (from `cost_sheet.json` and `questions.md`):

```
net revenue   = 22% × (GMV − discount) + delivery fee
contribution  = net revenue − rider cost (by IST hour) − ₹7 packaging − night store cost
store cost    = ₹2,300 × 16 night stores × 56 nights = ₹20,60,800,
                shared across each store-night's delivered orders
```

Delivered orders only. Window: 28 Sep to 22 Nov 2026 (8 weeks). Night = 00:00 to 03:59 IST.

| Rupees per order | 00–04 | 04–12 | 12–18 | 18–24 |
| --- | --- | --- | --- | --- |
| Net revenue | 113.71 | 138.61 | 139.42 | 138.83 |
| Rider | 58.00 | 34.00 | 34.00 | 35.83 |
| Packaging | 7.00 | 7.00 | 7.00 | 7.00 |
| Night store | 70.23 | 0 | 0 | 0 |
| **Margin** | **−21.52** | **97.61** | **98.42** | **96.00** |

| City | Night orders | Margin per night order | 8-week night result |
| --- | --- | --- | --- |
| Bengaluru | 10,070 | −1.77 | −₹17,816 |
| Mumbai | 8,973 | −9.41 | −₹84,422 |
| Gurugram | 5,239 | −50.65 | −₹2,65,380 |
| Hyderabad | 5,061 | −52.14 | −₹2,63,896 |

Sensitivity: if refunds also reduce GMV, night margin is −₹24.36 per order. If the whole refund is treated as a cost, it is −₹34.44. The conclusion does not change.

## 9. The 12 business questions (M3)

Each is answered with a SQL query in `questions.py`; results and queries are saved together in `answer_table.csv`.

| # | Question | Answer |
| --- | --- | --- |
| 1 | Delivered orders after cleaning, 16 weeks | 3,16,981 |
| 2 | Net GMV by city since launch, ranked | 1 Bengaluru ₹3,21,23,772; 2 Mumbai ₹2,91,64,027; 3 Gurugram ₹1,70,17,373; 4 Hyderabad ₹1,68,15,853 |
| 3 | Night share of orders since launch | 16.89% |
| 4 | AOV, night and day | ₹475.08 and ₹575.30 |
| 5 | On-time %, night and day | 80.31% and 66.58% |
| 6 | Contribution margin per order, night and day | −₹21.52 and ₹97.17 |
| 7 | City with the most negative night margin | Hyderabad (−₹52.14) |
| 8 | Night repeat rate | 85.72% (7,687 of 8,968 customers) |
| 9 | Refund rate, night and day | 2.72% and 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows with UTC timestamps | 1,02,224 |
| 12 | Night orders per assigned user, free vs control | 0.7467 vs 0.6501, **+14.86%** |

Note on Q5: night orders are promised in 15 minutes and day orders in 10. Measured against 10 minutes, only 28% of night orders are on time.

## 10. Experiment readout (M4)

**Design:** 21,098 customers got free night delivery and 20,902 paid ₹25 (control), assigned at launch. Every assigned customer is analysed, including those who never ordered at night. Intervals use 2,000 customer-level bootstrap samples.

**Randomisation checks:**

| Check | p-value |
| --- | --- |
| Group sizes | 0.339 |
| City mix | 0.492 |
| Pre-launch orders per customer | 0.826 |
| Pre-launch GMV per customer | 0.534 |
| Signup date | 0.009 (about 2 days apart; adjusting for it barely changes results) |

**Effects per assigned customer:**

| Measure | Control | Free | Difference (95% interval) |
| --- | --- | --- | --- |
| Night conversion % | 21.18 | 21.53 | +0.35 (−0.39 to 1.11), not significant |
| Night orders | 0.650 | 0.747 | +0.097 (0.067 to 0.125), +14.9% |
| Night AOV (₹) | 474.5 | 475.5 | +1.0 (−4.2 to 6.3), not significant |
| Margin per night order (₹) | 61.99 | 37.26 | −24.73 (−25.87 to −23.54) |
| Night margin (₹) | 40.30 | 27.82 | −12.48 (−14.13 to −10.86) |
| Day orders | 3.421 | 3.454 | +0.033 (−0.026 to 0.089), not significant |
| Total margin (₹) | 371.84 | 364.37 | −7.47 (−13.73 to −1.35), p = 0.016 |

Margins here are before store cost, which is the same in both groups.

**Novelty effect:** the lift in night orders was 37%, 27%, 12%, 14%, 10%, 13%, 7% and 0% in weeks 1 to 8 (trend −4.3 points per week, p = 0.002). In weeks 5 to 8 free delivery still lost ₹7.28 of night margin per customer.

**Honest limits:** seven measures were tested, so the total margin result (p = 0.016) would not survive a strict Bonferroni correction (0.007). The experiment tests the fee waiver, not whether night delivery should exist, because everyone had night delivery. It therefore cannot prove or disprove Growth's "habit" claim.

## 11. Dashboard (M5)

**Live link:** [Open the live dashboard](https://zippto-night-owl-unit-economics.streamlit.app/). To run it locally: `python -m streamlit run app.py` (after steps 1 to 6 above).

**Filters (sidebar):** city, hour band, experiment group and week range, plus a Reset button.

**KPIs:** orders, GMV, AOV, margin per order, total margin, repeat rate and on-time %.

| Tab | What it shows |
| --- | --- |
| Overview | The answer on one screen: margin by hour band, weekly night profit, three pieces of evidence and the decision |
| Trends | Any KPI by week, split by hour band, city or group |
| Unit economics | Margin waterfall for any hour band, and a city × hour band heatmap |
| Drill down | Click through city → store → hour |
| Store scenarios | Sliders to close night stores and see the profit change |
| Experiment | Effect cards, weekly lift with intervals, results table |
| Forecast | 4-week night demand by city |
| Ask the data | Plain-English questions answered from the data, each with how it was worked out |
| Get data | Summary tables and CSV downloads |

How KPIs are defined: repeat rate is the share of customers with 2 or more orders **within the current selection**; on time means delivered within the promised minutes; margin includes night store cost, which is allocated to each store-night's orders so store totals match Q6.

**Deploying on Streamlit Community Cloud:** connect this GitHub repository, select branch `main` and set `app.py` as the main file. The app reads `Data_and_Problem_Statement/dashboard_data.csv` and the committed experiment/forecast result files. A local `dashboard_data.csv.gz`, when present, takes precedence.

## 12. Bonus analyses

- **Do night users order more by day?** Night users' day orders per customer moved from 3.454 to 3.439 after launch; other customers moved from 3.399 to 3.437. No sign of extra daytime orders. This is not causal, because customers chose whether to order at night.
- **Store scenarios:** keeping 2 stores in Bengaluru and Mumbai and 1 in Gurugram and Hyderabad would turn the 8-week night result from −₹6.32 lakh to about +₹3.71 lakh if 80% of night orders stay. Orders needed to break even: 52% (Bengaluru), 60% (Mumbai), 52% (Gurugram), 51% (Hyderabad). This is a what-if with no distance or capacity data.
- **Ask the data chat:** type a question such as "margin per order in Gurugram" or click a suggestion. Answers are calculated from the same data as the report, show a table where useful, and explain how they were worked out.
- **4-week forecast:** same-weekday average by city, 23 Nov to 20 Dec 2026 (Bengaluru about 1,263, Mumbai 1,146, Gurugram 672, Hyderabad 635 night orders a week). On a 14-day test it was no better than repeating last week, so treat it as a rough baseline.

## 13. Key assumptions and judgment calls

- **Net revenue follows the cost sheet formula exactly**, so refunds are not deducted from margin. They appear in Q2 and Q9 and in the sensitivity above.
- **Cancelled orders** carry no revenue and no cost. Rows with `status = REFUNDED` are folded into their original delivered order.
- **Store cost** counts every night store for every night since launch (56 nights), including store-nights with no orders (there were none).
- **Delivered orders only** for Q3 to Q9 and Q12.
- Post-launch is 28 Sep to 22 Nov. All times are IST.

## 14. Limitations

- Eight weeks of night data cannot show seasonal or long-term habits.
- There is no control group without night delivery, so the incremental value of nights is unknown.
- Store scenarios assume remaining stores have capacity and order margins stay the same.
- No distance, capacity or rider-idle data was available.
- The "Ask the data" chat is rule-based: it understands a fixed set of question types (margin, orders, GMV, AOV, on-time, repeat rate, break-even, stores, cities, experiment, forecast, refunds, cleaning counts, recommendation) and says so when it does not understand. It uses no external AI service.

## 15. How AI was used (M7)

Claude helped profile the data, write the code and draft the report. Every figure was reproduced by running the scripts on the real files, and the cleaning was written twice (pandas and DuckDB SQL) with identical results. AI got three things wrong or incomplete, and one more was caught when the official questions arrived: details are in [`AI_LOG.md`](AI_LOG.md).

## 16. Troubleshooting

| Problem | Fix |
| --- | --- |
| `streamlit is not recognized` (Windows) | Run `python -m streamlit run app.py` |
| `ModuleNotFoundError` | Run the `pip install` line in section 6 |
| `FileNotFoundError: orders.csv` | Extract the source dataset files into `Data_and_Problem_Statement/` |
| Dashboard fails with a missing CSV | Run steps 4, 5 and 6 so the result files exist |
| Dashboard numbers differ from the report | Re-run steps 1 to 6 in order |
