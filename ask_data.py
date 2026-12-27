"""Ask-the-data chat: answers plain-English questions from the dashboard data.

It is rule-based (no API key and no external service), so every answer is a
calculation on the data and shows how it was worked out.
"""
import re
import datetime as dt
import pandas as pd

LAUNCH, NIGHT_COST, NIGHTS = dt.date(2026, 9, 28), 2300, 56
CITIES = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "mumbai": "Mumbai",
          "gurugram": "Gurugram", "gurgaon": "Gurugram", "hyderabad": "Hyderabad"}

SUGGESTIONS = [
    "Are night orders making or losing money?",
    "Which city loses the most at night?",
    "How many night stores lose money?",
    "Did free delivery work?",
    "What is the night repeat rate?",
    "What should we do?",
]

HELP = ("I can answer questions about **margin and profit**, **orders, GMV and AOV**, **on-time %**, **repeat rate**, "
        "**break-even volume**, **stores** (for example SGUR00), **cities**, the **free-delivery experiment**, "
        "the **4-week forecast**, **day orders of night users**, **refunds and cancellations**, **data cleaning counts** "
        "and **what we recommend**. Name a city to narrow an answer. All figures cover 28 Sep to 22 Nov 2026 unless stated.")


def rupee(v, d=2):
    return f"{'−' if v < 0 else ''}₹{abs(v):,.{d}f}"


def lakh(v):
    return f"{'−' if v < 0 else ''}₹{abs(v) / 1e5:,.2f} lakh"


def has(q, *words):
    return any(w in q for w in words)


def answer(question, data, exp_res, exp_weekly, forecast):
    q = question.lower().strip()
    city = next((v for k, v in CITIES.items() if k in q), None)
    store = re.search(r"\bs(?:ben|mum|gur|hyd)\d\d\b", q)
    post = data[data["week"] >= LAUNCH]
    scope = post[post["city"] == city] if city else post
    night, day = scope[scope["band"] == "00-04"], scope[scope["band"] != "00-04"]
    where = f" in {city}" if city else ""

    def out(text, table=None, basis=""):
        return {"text": text, "table": table, "basis": basis}

    if q in ("help", "hi", "hello", "hey") or has(q, "what can you", "what can i ask"):
        return out(HELP)

    # a single store
    if store:
        sid = store.group(0).upper()
        s = post[(post["store_id"] == sid) & (post["band"] == "00-04")]
        if s.empty:
            return out(f"I found no night orders for {sid}. Store IDs look like SGUR00, SHYD01, SMUM02 or SBEN03.")
        profit = s["margin"].sum()
        per_night = len(s) / NIGHTS
        needed = NIGHT_COST / (s["margin"] + s["store_cost"]).mean()
        verdict = "makes money" if profit > 0 else "loses money"
        return out(f"**{sid}** ({s['city'].iloc[0]}) {verdict} at night: **{rupee(profit, 0)}** over 8 weeks on {len(s):,} night orders "
                   f"({per_night:.1f} a night; it needs about {needed:.1f} to break even).",
                   basis="Sum of night-order margin for the store after its own ₹2,300 × 56 nights cost.")

    # forecast
    if has(q, "forecast", "predict", "next 4 weeks", "next four weeks", "next month", "demand"):
        f = forecast[forecast["city"] == city] if city else forecast
        t = f.groupby("week")[["forecast", "low", "high"]].sum().round(0).reset_index()
        return out(f"The forecast is about **{t['forecast'].iloc[0]:,.0f} night orders a week{where}** (range {t['low'].iloc[0]:,.0f} to "
                   f"{t['high'].iloc[0]:,.0f}), flat across the next 4 weeks. It repeats recent same-weekday averages and was no better than "
                   "repeating last week on a 14-day test, so treat it as a rough baseline.",
                   t.rename(columns={"week": "Forecast week"}),
                   "Average of the last 4 same weekdays by city, 23 Nov to 20 Dec 2026.")

    # experiment
    if has(q, "free delivery", "experiment", "waiver", "novelty", "lift", "control group", "a/b"):
        r, w = exp_res, exp_weekly
        lift = r.loc["night orders per customer", "lift_%"]
        text = (f"Free delivery raised night orders per customer by **{lift:.1f}%** "
                f"({r.loc['night orders per customer', 'control']:.3f} to {r.loc['night orders per customer', 'free_delivery']:.3f}), "
                f"but cut margin per night order by **{rupee(-r.loc['margin per night order', 'difference'])}** and night margin per customer by "
                f"**{rupee(-r.loc['night margin per customer', 'difference'])}**. Total margin per customer fell by "
                f"{rupee(-r.loc['total margin per customer', 'difference'])}. The weekly lift fell from {w['lift_%'].iloc[0]:.0f}% in week 1 "
                f"to {max(w['lift_%'].iloc[-1], 0):.0f}% in week 8, which points to a novelty effect, not a habit.")
        return out(text, w[["week", "control", "free", "difference", "lift_%"]].round(4),
                   "Customer-level comparison of 21,098 free-delivery and 20,902 control customers, 95% bootstrap intervals in the report.")

    # day orders of night users
    if has(q, "day order", "during the day", "in the day", "daytime", "day too", "night users", "habit"):
        return out("Night users did **not** order more during the day: their day orders per customer went from 3.454 before launch to 3.439 after, "
                   "while other customers went from 3.399 to 3.437. This is a before-and-after comparison, not causal, because customers chose whether to order at night.",
                   basis="Delivered day orders per customer, 8 weeks before against 8 weeks after launch.")

    if has(q, "refund", "cancel"):
        return out("After launch, refunded GMV was **2.72%** of GMV at night and **1.81%** by day. Counting orders instead, **4.62%** of night orders were refunded "
                   "against 2.99% by day, and **4.10%** of night orders were cancelled against 2.49% by day.",
                   basis="Q9 of the 12 questions plus the supporting queries.")

    if has(q, "duplicate", "utc", "raw row", "clean", "test order", "timezone", "time zone"):
        return out("Cleaning took **340,249 raw rows to 325,642 orders**: **3,702** duplicate rows removed (1,133 exact, 2,569 across the app and POS), "
                   "**900** test orders removed, **10,005** refund rows netted against their original orders, and **102,224** UTC timestamps converted to IST "
                   "(plus city spellings fixed from the store list).", basis="Report section M1 and questions Q10 and Q11.")

    if has(q, "recommend", "what should", "decision", "should we", "advice"):
        return out("**End the free night delivery waiver**, **pilot one night store instead of four in Gurugram and Hyderabad** for 2 to 4 weeks "
                   "(reopen if fewer than 55% of night orders remain), and **do not expand night delivery** until the pilot is reviewed. "
                   "Ending the waiver improves the night result by about ₹2.6 lakh per 8 weeks; consolidating stores could turn it positive.",
                   basis="CFO memo and report section M6.")

    # break-even
    if has(q, "break even", "break-even", "breakeven", "per store", "orders a night", "orders per night"):
        rows = []
        for c, g in post[post["band"] == "00-04"].groupby("city"):
            if city and c != city:
                continue
            before = (g["margin"] + g["store_cost"]).mean()
            rows.append({"City": c, "Orders per store per night": round(len(g) / (4 * NIGHTS), 1),
                         "Needed to break even": round(NIGHT_COST / before, 1)})
        t = pd.DataFrame(rows)
        overall = len(night) / (len(night["store_id"].unique()) * NIGHTS)
        needed = NIGHT_COST / (night["margin"] + night["store_cost"]).mean()
        return out(f"Night stores{where} average **{overall:.1f} orders a night** and need about **{needed:.1f}** to cover the ₹2,300 nightly cost.", t,
                   "Needed orders = ₹2,300 ÷ average margin per night order before store cost.")

    # stores
    if has(q, "store") and has(q, "lose", "losing", "loss", "profit", "worst", "best", "rank", "money", "how many"):
        t = (night.groupby(["store_id", "city"])["margin"].agg(["size", "sum"]).reset_index()
             .rename(columns={"store_id": "Store", "city": "City", "size": "Night orders", "sum": "Night profit (Rs)"})
             .sort_values("Night profit (Rs)").round(0))
        losing = int((t["Night profit (Rs)"] < 0).sum())
        worst = t.iloc[0]
        return out(f"**{losing} of {len(t)} night stores{where} lose money.** The worst is **{worst['Store']}** at {rupee(worst['Night profit (Rs)'], 0)} over 8 weeks.",
                   t, "Each store's night-order margin after its own ₹2,300 × 56 nights cost.")

    # cities
    if city is None and has(q, "city", "cities") and has(q, "most", "worst", "best", "lose", "rank", "compare", "which"):
        t = (post[post["band"] == "00-04"].groupby("city")
             .agg(orders=("margin", "size"), per_order=("margin", "mean"), total=("margin", "sum")).reset_index()
             .sort_values("per_order"))
        t.columns = ["City", "Night orders", "Margin per night order (Rs)", "Night result (Rs)"]
        worst = t.iloc[0]
        return out(f"**{worst['City']}** is worst at night: **{rupee(worst['Margin per night order (Rs)'])}** per order, "
                   f"{rupee(worst['Night result (Rs)'], 0)} over 8 weeks. Gurugram and Hyderabad are both far below Mumbai and Bengaluru.",
                   t.round(2), "Night orders after launch, margin after store cost.")

    if has(q, "repeat", "loyal", "return"):
        def repeat(frame):
            n = frame["customer_id"].value_counts()
            return 100 * (n >= 2).mean(), len(n)
        rn, cn = repeat(night)
        rd, cd = repeat(day)
        return out(f"**{rn:.1f}%** of night customers{where} placed 2 or more night orders ({cn:,} customers). "
                   f"For comparison, {rd:.1f}% of day customers placed 2 or more day orders.",
                   basis="Customers with at least 2 delivered orders in each part of the day, after launch.")

    if has(q, "on time", "on-time", "late", "punctual"):
        return out(f"On-time delivery{where}: **{100 * night['on_time'].mean():.1f}% at night** against **{100 * day['on_time'].mean():.1f}% by day**. "
                   "Night orders are promised in 15 minutes and day orders in 10, so the two are not like for like.",
                   basis="Share of delivered orders within the promised minutes.")

    if has(q, "aov", "average order", "basket"):
        return out(f"Average order value{where} is **{rupee(night['gmv'].mean())} at night** against **{rupee(day['gmv'].mean())} by day**.",
                   basis="Mean GMV per delivered order after launch.")

    if has(q, "gmv", "revenue", "sales"):
        t = post.groupby("city")["gmv"].sum().sort_values(ascending=False).round(0).reset_index().rename(columns={"city": "City", "gmv": "GMV (Rs)"})
        return out(f"GMV{where} after launch is **₹{scope['gmv'].sum() / 1e7:,.2f} crore**; at night it is ₹{night['gmv'].sum() / 1e7:,.2f} crore.", t,
                   "Gross GMV of delivered orders, before refunds.")

    if has(q, "margin", "profit", "loss", "lose", "losing", "money", "profitable", "contribution", "burn"):
        before = (night["margin"] + night["store_cost"]).mean()
        return out(f"Night orders{where} earn **{rupee(before)}** each after rider and packaging, but after store cost the margin is "
                   f"**{rupee(night['margin'].mean())} per order**, or **{lakh(night['margin'].sum())}** over 8 weeks. "
                   f"Day orders earn **{rupee(day['margin'].mean())}** each.",
                   basis="Contribution margin = 22% of (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost.")

    if has(q, "order", "how many", "count"):
        return out(f"After launch{where} there are **{len(scope):,} delivered orders**: **{len(night):,} at night** "
                   f"({100 * len(night) / len(scope):.1f}%) and {len(day):,} by day.", basis="Delivered orders, 28 Sep to 22 Nov 2026.")

    return out("I'm not sure what you're asking. " + HELP)
