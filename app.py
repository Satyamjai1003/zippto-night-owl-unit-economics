# Zippto Night Owl dashboard. Run with: python -m streamlit run app.py
import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ask_data import answer, SUGGESTIONS
from project_paths import data_file, output_file

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
LAUNCH, NIGHT_COST, NIGHTS, NIGHT_STORES = dt.date(2026, 9, 28), 2300, 56, 16

# ---------- look and feel ----------
INK, MUTED, CARD, LINE = "#E6EAF5", "#8B95B5", "#121A33", "#222C4D"
AMBER, RED, TEAL, VIOLET, SKY = "#F5B942", "#FF6B6B", "#2DD4BF", "#8B7CF6", "#38BDF8"
BAND_COLORS = {"00-04": VIOLET, "04-12": SKY, "12-18": TEAL, "18-24": AMBER}
GROUP_COLORS = {"control": "#94A3B8", "free_delivery": AMBER}
SCALE = [[0, RED], [0.5, "#243055"], [1, TEAL]]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown {{ font-family: 'Inter', sans-serif; }}
.block-container {{ padding-top: 1.6rem; max-width: 1500px; }}
#MainMenu, footer {{ visibility: hidden; }}
.hero {{ background: linear-gradient(120deg, #1B2250 0%, #0F1530 55%, #2A1F4D 100%);
        border: 1px solid {LINE}; border-radius: 18px; padding: 26px 30px; margin-bottom: 18px; }}
.hero h1 {{ margin: 0; font-size: 2rem; font-weight: 800; letter-spacing: -0.02em; }}
.hero p {{ margin: 6px 0 14px 0; color: {MUTED}; font-size: 0.98rem; }}
.chip {{ display: inline-block; padding: 5px 12px; border-radius: 999px; font-size: 0.8rem; font-weight: 600;
        margin-right: 8px; border: 1px solid {LINE}; background: rgba(255,255,255,0.04); }}
.chip.bad {{ color: {RED}; border-color: rgba(255,107,107,.4); background: rgba(255,107,107,.08); }}
.chip.good {{ color: {TEAL}; border-color: rgba(45,212,191,.4); background: rgba(45,212,191,.08); }}
.chip.warn {{ color: {AMBER}; border-color: rgba(245,185,66,.4); background: rgba(245,185,66,.08); }}
.kpi {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 14px; padding: 14px 18px; height: 100%; }}
.kpi .l {{ color: {MUTED}; font-size: 0.74rem; font-weight: 600; text-transform: uppercase; letter-spacing: .06em; }}
.kpi .v {{ font-size: 1.75rem; font-weight: 800; line-height: 1.25; margin-top: 2px; }}
.kpi .s {{ color: {MUTED}; font-size: 0.76rem; margin-top: 2px; }}
.kpi.neg .v {{ color: {RED}; }} .kpi.pos .v {{ color: {TEAL}; }} .kpi.amb .v {{ color: {AMBER}; }}
.note {{ background: rgba(245,185,66,.07); border-left: 3px solid {AMBER}; border-radius: 8px;
        padding: 10px 14px; margin: 6px 0 14px 0; color: {INK}; font-size: 0.92rem; }}
.panel {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 14px; padding: 16px 20px; height: 100%; }}
.panel h4 {{ margin: 0 0 6px 0; font-size: 1rem; }} .panel p {{ margin: 0; color: {MUTED}; font-size: 0.9rem; }}
.panel b {{ color: {INK}; }}
.brand {{ font-size: 1.25rem; font-weight: 800; }} .brandsub {{ color: {MUTED}; font-size: 0.8rem; margin-bottom: 8px; }}
div[data-baseweb="tab-list"] {{ gap: 4px; }}
button[data-baseweb="tab"] {{ border-radius: 10px 10px 0 0; padding: 8px 16px; font-weight: 600; }}
[data-testid="stSidebar"] {{ border-right: 1px solid {LINE}; }}
</style>
""", unsafe_allow_html=True)

def style(fig, height=380):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", size=12, color=INK), height=height,
                      margin=dict(l=10, r=10, t=75, b=10), legend=dict(orientation="h", y=1.04, yanchor="bottom", x=0, title_text=""),
                      title=dict(font=dict(size=15)))
    fig.update_xaxes(gridcolor=LINE, zeroline=False)
    fig.update_yaxes(gridcolor=LINE, zeroline=False)
    return fig

def card(label, value, sub="", tone=""):
    return f'<div class="kpi {tone}"><div class="l">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>'

def lakh(x):
    return f"{'−' if x < 0 else ''}₹{abs(x) / 1e5:,.2f} lakh"

def rupee(x, d=1):
    return f"{'−' if x < 0 else ''}₹{abs(x):,.{d}f}"

@st.cache_data
def load():
    dashboard_data_path = next(
        (path for path in (output_file("dashboard_data.csv.gz"), data_file("dashboard_data.csv")) if path.is_file()),
        None,
    )
    if dashboard_data_path is None:
        raise FileNotFoundError(
            "Dashboard data is missing. Run `python prepare_dashboard.py` or provide "
            "`Data_and_Problem_Statement/dashboard_data.csv`."
        )

    d = pd.read_csv(dashboard_data_path, parse_dates=["week"])
    d["week"] = d["week"].dt.date
    res = pd.read_csv(output_file("experiment_results.csv"), index_col=0)
    return (
        d,
        pd.read_csv(output_file("experiment_weekly.csv")),
        pd.read_csv(output_file("night_forecast.csv")),
        res,
    )

data, exp_weekly, forecast, exp_res = load()
post = data[data["week"] >= LAUNCH]
night_all = post[post["band"] == "00-04"]
day_all = post[post["band"] != "00-04"]

# ---------- sidebar ----------
weeks = sorted(data["week"].unique())
DEFAULT_WEEKS = (LAUNCH, weeks[-1])
for key, default in [("f_city", []), ("f_band", []), ("f_group", [])]:
    st.session_state.setdefault(key, default)

def reset_filters():
    for key, default in [("f_city", []), ("f_band", []), ("f_group", []), ("f_weeks", DEFAULT_WEEKS)]:
        st.session_state[key] = default

with st.sidebar:
    st.markdown('<div class="brand">🦉 Zippto Night Owl</div><div class="brandsub">Late-night delivery: profit or burn?</div>',
                unsafe_allow_html=True)
    st.markdown("##### Filters")
    cities = st.multiselect("City", sorted(data["city"].unique()), key="f_city", placeholder="All cities")
    bands = st.multiselect("Hour band (IST)", sorted(data["band"].unique()), key="f_band", placeholder="All bands")
    groups = st.multiselect("Experiment group", sorted(data["group"].unique()), key="f_group", placeholder="Both groups")
    first, last = st.select_slider("Weeks (start date)", options=weeks, value=DEFAULT_WEEKS, key="f_weeks")
    st.button("Reset filters", on_click=reset_filters, width="stretch")
    st.caption("Filters apply to the Trends, Unit economics, Drill down and Get data tabs.")
    with st.expander("About this assignment", expanded=True):
        st.markdown(f"""
**The question.** Zippto, a 10-minute grocery app, launched 00:00–04:00 IST delivery in 4 cities on **28 Sep 2026** and waived the night delivery fee for a random half of users. The CFO thinks nights burn cash; Growth says they build a habit.

**The data.** 16 weeks (3 Aug–22 Nov 2026): 325,642 orders after cleaning, 42,000 customers, 28 stores ({NIGHT_STORES} run at night).

**How margin is built.** 22% of (GMV − discount) + delivery fee, minus rider cost by hour, ₹7 packaging and ₹2,300 per night store per night (cost sheet).

**Definitions.** Night = 00:00–03:59 IST. Delivered orders only. Duplicates, test orders and city spellings fixed; refunds netted off the original order.
""")
    with st.expander("How to use"):
        st.markdown("- **Overview:** the answer in one screen.\n- **Drill down:** click a city, then a store.\n"
                    "- **Store scenarios:** close night stores and see the profit.\n- **Get data:** download what you see.")

df = data[data["week"].between(first, last)]
for column, chosen in [("city", cities), ("band", bands), ("group", groups)]:
    if chosen:
        df = df[df[column].isin(chosen)]

def kpis(d):
    per_customer = d["customer_id"].value_counts()
    return {"Orders": len(d), "GMV (Rs)": d["gmv"].sum(), "AOV (Rs)": d["gmv"].mean(),
            "Margin per order (Rs)": d["margin"].mean(), "Total margin (Rs)": d["margin"].sum(),
            "Repeat rate %": 100 * (per_customer >= 2).mean(), "On time %": 100 * d["on_time"].mean()}

def table(d, by):
    return pd.DataFrame([{by: key, **kpis(part)} for key, part in d.groupby(by)])

COLUMNS = {"Orders": st.column_config.NumberColumn(format="%d"),
           "GMV (Rs)": st.column_config.NumberColumn(format="%.0f"),
           "AOV (Rs)": st.column_config.NumberColumn(format="%.1f"),
           "Margin per order (Rs)": st.column_config.NumberColumn(format="%.2f"),
           "Total margin (Rs)": st.column_config.NumberColumn(format="%.0f"),
           "Repeat rate %": st.column_config.NumberColumn(format="%.1f"),
           "On time %": st.column_config.NumberColumn(format="%.1f")}

def show(frame):
    st.dataframe(frame, hide_index=True, column_config=COLUMNS, width="stretch")

# ---------- hero ----------
n_margin, d_margin = night_all["margin"].mean(), day_all["margin"].mean()
n_total = night_all["margin"].sum()
need = NIGHT_COST / (night_all["margin"].mean() + night_all["store_cost"].mean())
actual = len(night_all) / (NIGHT_STORES * NIGHTS)
st.markdown(f"""
<div class="hero"><h1>Do late-night orders make money?</h1>
<p>Delivery between midnight and 4 AM, 28 Sep to 22 Nov 2026, across Bengaluru, Mumbai, Gurugram and Hyderabad.</p>
<span class="chip bad">Night margin {rupee(n_margin)} per order</span>
<span class="chip bad">Night result {lakh(n_total)} over 8 weeks</span>
<span class="chip good">Day margin {rupee(d_margin)} per order</span>
<span class="chip warn">Stores average {actual:.0f} orders a night, need {need:.0f}</span></div>
""", unsafe_allow_html=True)

if df.empty:
    st.info("No delivered orders match these filters. Press Reset filters.")
    st.stop()

# ---------- KPI cards ----------
total = kpis(df)
tone = "neg" if total["Margin per order (Rs)"] < 0 else "pos"
row1 = st.columns(4)
row1[0].markdown(card("Orders", f"{total['Orders']:,.0f}", "delivered"), unsafe_allow_html=True)
row1[1].markdown(card("GMV", f"₹{total['GMV (Rs)'] / 1e7:,.2f} Cr", f"₹{total['GMV (Rs)']:,.0f}"), unsafe_allow_html=True)
row1[2].markdown(card("Avg order value", f"₹{total['AOV (Rs)']:,.1f}", "GMV per order"), unsafe_allow_html=True)
row1[3].markdown(card("Margin per order", rupee(total["Margin per order (Rs)"]), "after rider, packaging, store", tone),
                 unsafe_allow_html=True)
st.write("")
row2 = st.columns(4)
row2[0].markdown(card("Total margin", lakh(total["Total margin (Rs)"]), "selection", tone), unsafe_allow_html=True)
row2[1].markdown(card("Repeat rate", f"{total['Repeat rate %']:.1f}%", "customers with 2+ orders"), unsafe_allow_html=True)
row2[2].markdown(card("On time", f"{total['On time %']:.1f}%", "within promise (night 15 min, day 10)"), unsafe_allow_html=True)
selected = ", ".join(x for x in [", ".join(cities), ", ".join(bands), ", ".join(groups)] if x) or "Everything"
row2[3].markdown(card("Selection", f"{first:%d %b} to {last + dt.timedelta(days=6):%d %b}", selected, "amb"), unsafe_allow_html=True)
st.write("")

tabs = st.tabs(["🏁 Overview", "📈 Trends", "💰 Unit economics", "🔍 Drill down",
                "🏬 Store scenarios", "🧪 Experiment", "🔮 Forecast", "💬 Ask the data", "⬇️ Get data"])

# ---------- overview ----------
with tabs[0]:
    st.markdown('<div class="note"><b>The answer:</b> each night order earns money after rider and packaging, '
                'but not enough to pay for 16 night stores that average about 33 orders a night.</div>', unsafe_allow_html=True)
    left, right = st.columns(2)
    bands_post = post.groupby("band").agg(margin=("margin", "mean"), orders=("margin", "size")).reset_index()
    fig = px.bar(bands_post, x="band", y="margin", text=bands_post["margin"].round(1),
                 color=bands_post["margin"] > 0, color_discrete_map={True: TEAL, False: RED},
                 title="Margin per order by hour band, after launch (Rs)", labels={"margin": "", "band": ""})
    fig.update_layout(showlegend=False)
    fig.update_xaxes(type="category")
    left.plotly_chart(style(fig, 340))
    weekly = night_all.groupby("week")["margin"].sum().reset_index()
    fig = px.bar(weekly, x="week", y="margin", title="Night profit by week, after store cost (Rs)",
                 labels={"margin": "", "week": ""}, color_discrete_sequence=[RED])
    right.plotly_chart(style(fig, 340))

    r = exp_res
    c1, c2, c3 = st.columns(3)
    c1.markdown(f'<div class="panel"><h4>1 · Nights lose money</h4><p>A night order earns <b>{rupee(night_all["margin"].mean() + night_all["store_cost"].mean())}</b> '
                f'before store cost, but carries <b>{rupee(night_all["store_cost"].mean())}</b> of it. Result: <b>{rupee(n_margin)}</b> per order, '
                f'<b>{lakh(n_total)}</b> in total.</p></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="panel"><h4>2 · Free delivery does not pay</h4><p>It raised night orders by <b>{r.loc["night orders per customer", "lift_%"]:.0f}%</b> '
                f'but cut night margin per customer by <b>{rupee(-r.loc["night margin per customer", "difference"], 2)}</b>. The lift faded to zero by week 8.</p></div>',
                unsafe_allow_html=True)
    c3.markdown('<div class="panel"><h4>3 · Decision</h4><p><b>End the fee waiver.</b> Pilot one night store instead of four in Gurugram and Hyderabad. '
                'Do not expand nights until the pilot is reviewed.</p></div>', unsafe_allow_html=True)

# ---------- trends ----------
with tabs[1]:
    a, b = st.columns([2, 1])
    metric = a.selectbox("Measure", list(total), index=3)
    split = b.radio("Split by", ["band", "city", "group"], horizontal=True)
    trend = pd.DataFrame([{"week": w, split: s, metric: kpis(part)[metric]} for (w, s), part in df.groupby(["week", split])])
    colors = BAND_COLORS if split == "band" else GROUP_COLORS if split == "group" else None
    fig = px.line(trend, x="week", y=metric, color=split, markers=True, color_discrete_map=colors, title=f"{metric} by week")
    st.plotly_chart(style(fig, 400))
    show(table(df, split))

# ---------- unit economics ----------
with tabs[2]:
    band = st.selectbox("Show the margin build-up for", sorted(df["band"].unique()))
    a, b = st.columns([1, 1])
    sel = df[df["band"] == band]
    steps = [sel["net_revenue"].mean(), -sel["rider_cost"].mean(), -7, -sel["store_cost"].mean()]
    fig = go.Figure(go.Waterfall(
        x=["Net revenue", "Rider", "Packaging", "Night store", "Margin"], y=steps + [0],
        measure=["relative"] * 4 + ["total"], text=[f"{v:,.1f}" for v in steps + [sum(steps)]], textposition="outside",
        increasing=dict(marker=dict(color=TEAL)), decreasing=dict(marker=dict(color=RED)),
        totals=dict(marker=dict(color=VIOLET)), connector=dict(line=dict(color=LINE))))
    fig.update_layout(title=f"Rupees per order, hour band {band}", showlegend=False)
    a.plotly_chart(style(fig, 400))
    heat = df.pivot_table(index="city", columns="band", values="margin", aggfunc="mean")
    fig = px.imshow(heat.round(1), text_auto=True, aspect="auto", color_continuous_scale=SCALE,
                    color_continuous_midpoint=0, title="Margin per order (Rs): red loses money")
    fig.update_xaxes(type="category", title_text="Hour band (IST)")
    fig.update_layout(coloraxis_showscale=False)
    b.plotly_chart(style(fig, 400))

# ---------- drill down ----------
with tabs[3]:
    st.markdown('<div class="note">Click a city, then a store, to open it. Click the bar at the top to go back. '
                'Box size is orders; colour is margin per order. Tip: choose hour band 00-04 in the sidebar to see where the night losses sit.</div>', unsafe_allow_html=True)
    tree = (df.groupby(["city", "store_id", "hour"]).agg(orders=("margin", "size"), margin=("margin", "sum")).reset_index())
    tree["margin_per_order"] = tree["margin"] / tree["orders"]
    tree["hour"] = tree["hour"].map(lambda h: f"{h:02d}:00")
    fig = px.treemap(tree, path=[px.Constant("All cities"), "city", "store_id", "hour"], values="orders",
                     color="margin_per_order", color_continuous_scale=SCALE, color_continuous_midpoint=0, range_color=(-60, 100), maxdepth=2)
    st.plotly_chart(style(fig, 460))
    a, b = st.columns(2)
    city = a.selectbox("City to open", ["All cities"] + sorted(df["city"].unique()))
    if city == "All cities":
        show(table(df, "city"))
    else:
        inside = df[df["city"] == city]
        store = b.selectbox("Store to open", ["All stores"] + sorted(inside["store_id"].unique()))
        show(table(inside, "store_id") if store == "All stores" else table(inside[inside["store_id"] == store], "hour"))

# ---------- store scenarios ----------
with tabs[4]:
    night = post[post["band"] == "00-04"].copy()
    if cities:
        night = night[night["city"].isin(cities)]
    night["before_store"] = night["margin"] + night["store_cost"]
    st.markdown('<div class="note">What if some night stores close? Pick how many stay open in each city and how many night orders '
                'move to the stores that remain. A what-if, not a prediction: it assumes unchanged order margin and enough capacity.</div>',
                unsafe_allow_html=True)
    kept_share = st.slider("Share of night orders kept after closing stores (%)", 40, 100, 80, 5)
    cols = st.columns(max(len(night["city"].unique()), 1))
    rows = []
    for col, (city, g) in zip(cols, night.groupby("city")):
        kept = col.slider(f"{city}: stores kept", 0, 4, 4, key=f"kept_{city}")
        profit = (kept_share / 100 if kept < 4 else 1) * g["before_store"].sum() - kept * NIGHT_COST * NIGHTS
        rows.append({"city": city, "today": g["margin"].sum(), "scenario": 0 if kept == 0 else profit})
    s = pd.DataFrame(rows)
    change = s["scenario"].sum() - s["today"].sum()
    m1, m2, m3 = st.columns(3)
    m1.markdown(card("Night profit today", lakh(s["today"].sum()), "8 weeks, all night stores", "neg"), unsafe_allow_html=True)
    m2.markdown(card("Scenario night profit", lakh(s["scenario"].sum()), "your choices", "pos" if s["scenario"].sum() > 0 else "neg"), unsafe_allow_html=True)
    m3.markdown(card("Change", lakh(change), "scenario minus today", "pos" if change > 0 else ""), unsafe_allow_html=True)
    long = s.melt("city", var_name="case", value_name="profit")
    fig = px.bar(long, x="city", y="profit", color="case", barmode="group", title="Night profit by city (Rs)",
                 color_discrete_map={"today": "#94A3B8", "scenario": AMBER}, labels={"profit": "", "city": ""})
    st.plotly_chart(style(fig, 360))
    stores = night.groupby(["store_id", "city"])["margin"].sum().reset_index().sort_values("margin")
    fig = px.bar(stores, x="margin", y="store_id", orientation="h", color=stores["margin"] > 0,
                 color_discrete_map={True: TEAL, False: RED}, title="Night profit by store, 8 weeks (Rs)",
                 labels={"margin": "", "store_id": ""})
    fig.update_layout(showlegend=False)
    st.plotly_chart(style(fig, 420))

# ---------- experiment ----------
with tabs[5]:
    r = exp_res
    st.markdown('<div class="note">Free night delivery against a ₹25 fee, 21,098 vs 20,902 customers chosen at random. '
                'Filters do not apply to this tab.</div>', unsafe_allow_html=True)
    e = st.columns(4)
    e[0].markdown(card("Night orders per customer", f"{r.loc['night orders per customer', 'lift_%']:+.1f}%",
                       f"{r.loc['night orders per customer', 'control']:.3f} → {r.loc['night orders per customer', 'free_delivery']:.3f}", "amb"), unsafe_allow_html=True)
    e[1].markdown(card("Night conversion", f"{r.loc['night conversion %', 'difference']:+.2f} pts",
                       f"95% interval {r.loc['night conversion %', 'low_95']:+.2f} to {r.loc['night conversion %', 'high_95']:+.2f}: not significant"), unsafe_allow_html=True)
    e[2].markdown(card("Margin per night order", rupee(r.loc["margin per night order", "difference"], 2),
                       "before store cost", "neg"), unsafe_allow_html=True)
    e[3].markdown(card("Total margin per customer", rupee(r.loc["total margin per customer", "difference"], 2),
                       f"95% interval {r.loc['total margin per customer', 'low_95']:.2f} to {r.loc['total margin per customer', 'high_95']:.2f}", "neg"), unsafe_allow_html=True)
    st.write("")
    fig = go.Figure(go.Scatter(
        x=exp_weekly["week"], y=exp_weekly["difference"], mode="lines+markers", line=dict(color=AMBER, width=3),
        error_y=dict(type="data", symmetric=False, array=exp_weekly["high_95"] - exp_weekly["difference"],
                     arrayminus=exp_weekly["difference"] - exp_weekly["low_95"], color=MUTED)))
    fig.add_hline(y=0, line_dash="dash", line_color=MUTED)
    fig.update_layout(title="Extra night orders per customer from free delivery, by week (95% interval): the lift fades",
                      xaxis_title="Week since launch", yaxis_title="")
    fig.update_xaxes(dtick=1)
    st.plotly_chart(style(fig, 380))
    table_view = r.reset_index().rename(columns={"index": "measure"})
    st.dataframe(table_view, hide_index=True, width="stretch", column_config={
        c: st.column_config.NumberColumn(format="%.3f") for c in table_view.columns if c != "measure"})
    st.caption("p-value 0.001 means 0.001 or lower. Margin figures exclude store cost, which is the same in both groups.")

# ---------- forecast ----------
with tabs[6]:
    f = forecast[forecast["city"].isin(cities)] if cities else forecast
    st.markdown('<div class="note">Same-weekday average of the last 4 weeks, so the weeks are flat by design. '
                'On a 14-day test it was no better than repeating last week. It assumes no change to fees or stores.</div>', unsafe_allow_html=True)
    fig = px.line(f, x="week", y="forecast", color="city", markers=True,
                  error_y=f["high"] - f["forecast"], error_y_minus=f["forecast"] - f["low"],
                  title="Night orders per week, 23 November to 20 December",
                  labels={"forecast": "Forecast night orders", "week": "Forecast week"})
    fig.update_xaxes(dtick=1)
    st.plotly_chart(style(fig, 400))

# ---------- ask the data ----------
with tabs[7]:
    st.markdown('<div class="note">Ask a question in plain English. Answers are calculated from the order data (28 Sep to 22 Nov 2026, '
                'all filters ignored) and show how they were worked out. Try a city name to narrow an answer.</div>', unsafe_allow_html=True)
    st.session_state.setdefault("chat", [])
    picks = st.columns(3)
    for i, suggestion in enumerate(SUGGESTIONS):
        if picks[i % 3].button(suggestion, key=f"suggest_{i}", width="stretch"):
            st.session_state["pending_question"] = suggestion
    typed = st.chat_input("Ask the data, for example: margin per order in Gurugram")
    question = typed or st.session_state.pop("pending_question", None)
    if question:
        reply = answer(question, data, exp_res, exp_weekly, forecast)
        st.session_state["chat"] += [{"role": "user", "text": question}, {"role": "assistant", **reply}]
    if st.session_state["chat"]:
        st.button("Clear chat", on_click=lambda: st.session_state.update(chat=[]))
    for message in st.session_state["chat"]:
        with st.chat_message(message["role"]):
            st.markdown(message["text"])
            if message.get("table") is not None:
                st.dataframe(message["table"], hide_index=True, width="stretch")
            if message.get("basis"):
                st.caption("How this was worked out: " + message["basis"])

# ---------- get data ----------
with tabs[8]:
    st.markdown(f"**{len(df):,} orders** match your filters.")
    by = st.selectbox("Summarise by", ["city", "store_id", "week", "band", "hour", "group"])
    summary = table(df, by)
    show(summary)
    st.download_button("Download summary (CSV)", summary.round(3).to_csv(index=False), f"summary_by_{by}.csv", "text/csv")
    if st.checkbox("Prepare order-level file"):
        st.download_button("Download filtered orders (CSV)", df.to_csv(index=False), "filtered_orders.csv", "text/csv")

st.caption("Zippto Night Owl · IST times · delivered orders · margin follows the cost sheet. Built for the Data Analyst (Gen AI) assignment.")
