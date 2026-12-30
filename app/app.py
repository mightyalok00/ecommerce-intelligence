import os
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = str(Path(__file__).resolve().parents[1])
if sys.path[0] != ROOT:
    sys.path.insert(0, ROOT)

from app.data_sources import ARTIFACTS, saved_report, transactions
from app.forecasting import forecast, weekly_demand
from app.forecast_quality import monitor
from app.monitoring import (
    DATA_MAX_AGE_DAYS, MODEL_MAX_AGE_DAYS, freshness, input_shift, record_forecast, score_forecasts,
)

from app.adaptive_serving import (
    forecast_preview, historical_policy, recommendation_audit, recommendation_preview, segment_snapshot,
    shared_basket_counts,
)
from app.retailgpt_ui import launcher

st.set_page_config(
    page_title="Retail Intelligence", page_icon=Path(__file__).with_name("retail-favicon.gif"), layout="wide",
)

st.html("""
<style>
.block-container {max-width: 1320px; padding-top: 2.5rem;}
.retail-hero {
  background: radial-gradient(ellipse at 90% 5%, #236b5a, transparent 55%), #12352e;
  color: #f4fff9; padding: clamp(1.3rem, 4vw, 3rem); border-radius: 1.1rem;
  margin-bottom: 1.25rem; border: 1px solid #246353;
}
.retail-hero h1 {
  font-family: Georgia, serif; font-size: clamp(2rem, 5vw, 3.9rem);
  color: #f4fff9; margin: 0; padding: 0; line-height: 1.08; letter-spacing: -.04em;
}
.retail-hero p {margin: .7rem 0 0; color: #d1e9dd; font-size: 1.03rem;}
[data-testid="stMetric"] {
  background: #ffffff; border: 1px solid #dbe7df; border-radius: .9rem;
  padding: 1rem 1rem .8rem;
}
[data-testid="stMetricValue"] {font-size: clamp(1.15rem, 2.2vw, 1.9rem);}
</style>
""")

TEAL = "#087D73"
BLUE = "#405886"
CORAL = "#C25742"
PAGES = ["Executive overview", "SQL analytics", "Customer segmentation",
         "Demand forecasting", "Recommendations", "Model monitoring", "MySQL reports"]

def header(title, description):
    st.html(f'<section class="retail-hero"><h1>{title}</h1><p>{description}</p></section>')

def chart(fig, *, alt=None):
    fig.update_layout(
        height=330, margin=dict(l=8, r=12, t=12, b=12),
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(color="#17362F"), hovermode="closest",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    fig.update_yaxes(gridcolor="#E5EEE8")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, alt=alt)

SALES_FILTERS = ("sales_dates", "sales_preset", "sales_countries", "sales_products",
                 "sales_search", "sales_buyer", "sales_comparison", "sales_measure")
SEGMENT_LABELS = {0: "Recent repeat buyers", 1: "Less recent buyers", 2: "Frequent high spenders"}


def apply_sales_preset(end):
    if st.session_state.sales_preset == "Custom":
        return
    days = {"Last 30 dataset days": 30, "Last 90 dataset days": 90}.get(st.session_state.sales_preset)
    st.session_state.sales_dates = (max(st.session_state.sales_start, end - timedelta(days=days - 1)), end) if days else (
        st.session_state.sales_start, end,
    )


def reset_sales_filters():
    for key in SALES_FILTERS:
        st.session_state.pop(key, None)


def date_range(lines, first, last):
    return lines.loc[lines["invoice_datetime"].ge(first)
                     & lines["invoice_datetime"].lt(last + pd.Timedelta(days=1))]


def filtered_lines(*, analytics=False):
    with st.spinner("Loading transaction data..."):
        lines, source = transactions()
    start = lines["invoice_datetime"].min().date()
    end = lines["invoice_datetime"].max().date()
    st.session_state.sales_start = start
    with st.sidebar:
        st.subheader("Sales filters")
        st.button("Reset filters", on_click=reset_sales_filters)
        if not analytics:
            st.selectbox("Date preset", ["All data", "Last 30 dataset days", "Last 90 dataset days", "Custom"],
                         key="sales_preset", persist_state="session", on_change=apply_sales_preset, args=(end,))
        dates = st.date_input("Invoice dates", (start, end), min_value=start, max_value=end,
                              key="sales_dates", persist_state="session",
                              on_change=lambda: setattr(st.session_state, "sales_preset", "Custom"))
        countries = st.multiselect("Country", sorted(lines["country"].unique()), placeholder="All countries",
                                   key="sales_countries", persist_state="session")
        products = st.multiselect("Stock code", sorted(lines["stock_code"].unique()), placeholder="All stock codes",
                                  key="sales_products", persist_state="session")
        if analytics:
            search = st.text_input("Product name or stock code", key="sales_search", persist_state="session").strip()
            buyer = st.selectbox("Buyer type", ["All buyers", "Identified", "Anonymous"],
                                 key="sales_buyer", persist_state="session")
    st.caption(f"{source} · Dataset: {start:%d %b %Y} to {end:%d %b %Y}. December 2011 is partial.")
    if len(dates) != 2:
        st.info("Select an end date to apply the filter.")
        return None
    if countries:
        lines = lines.loc[lines["country"].isin(countries)]
    if products:
        lines = lines.loc[lines["stock_code"].isin(products)]
    if analytics and search:
        lines = lines.loc[lines["stock_code"].str.contains(search, case=False, regex=False)
                          | lines["description"].str.contains(search, case=False, regex=False, na=False)]
    if analytics and buyer != "All buyers":
        lines = lines.loc[lines["customer_id"].notna().eq(buyer == "Identified")]
    first, last = map(pd.Timestamp, dates)
    summary = [f"{first:%d %b %Y} to {last:%d %b %Y}"]
    if countries:
        summary.append(", ".join(countries) if len(countries) <= 3 else f"{len(countries)} countries")
    if products:
        summary.append(", ".join(products) if len(products) <= 3 else f"{len(products)} stock codes")
    if analytics and search:
        summary.append(f"Product search: {search}")
    if analytics and buyer != "All buyers":
        summary.append(f"{buyer} buyers")
    st.text(" · ".join(summary))
    filtered = date_range(lines, first, last)
    if filtered.empty:
        st.info("No sales or returns match these filters.")
        return None
    return filtered, lines, first, last, pd.Timestamp(start), pd.Timestamp(end)


def overview():
    header("Retail intelligence", "Sales, orders and returns from the Online Retail dataset.")
    selection = filtered_lines()
    if selection is None:
        return
    lines, comparable, first, last, start, end = selection
    comparison = st.selectbox("Compare net sales with", ["No comparison", "Previous period", "Same dates last year"],
                              key="sales_comparison", persist_state="session")
    delta = None
    if comparison != "No comparison":
        if comparison == "Previous period":
            length = last - first + pd.Timedelta(days=1)
            previous_first, previous_last = first - length, last - length
        else:
            previous_first, previous_last = first - pd.DateOffset(years=1), last - pd.DateOffset(years=1)
        if previous_first < start or previous_last > end:
            st.info("The comparison period is outside the available data.")
        else:
            previous = date_range(comparable, previous_first, previous_last)
            difference = lines["signed_amount"].sum() - previous["signed_amount"].sum()
            delta = f"{'+' if difference >= 0 else '-'}£{abs(difference):,.2f}"
            st.caption(f"Comparison: {previous_first:%d %b %Y} to {previous_last:%d %b %Y} · same country and product filters")
    sales = lines.loc[lines["line_type"].eq("sale")]
    orders = sales["invoice_no"].nunique()
    net = lines["signed_amount"].sum()
    if not st.session_state.get("overview_cards_seen"):
        st.html("""<style>
        @media (prefers-reduced-motion: no-preference) {
          .st-key-overview_cards { animation: retail-appear 380ms ease-out both; }
          @keyframes retail-appear { from {opacity: .55; transform: translateY(6px);} }
        }
        </style>""")
        st.session_state.overview_cards_seen = True
    cards = st.container(key="overview_cards").columns(4)
    cards[0].metric("Net sales", f"£{net:,.2f}", delta=delta, delta_arrow="off")
    cards[1].metric("Purchase orders", f"{orders:,}")
    cards[2].metric("Identified buyers", f"{sales['customer_id'].nunique():,}")
    gross_order = sales["signed_amount"].sum() / orders if orders else None
    cards[3].metric("Avg. order value", f"£{gross_order:,.2f}" if orders else "—",
                    help="Gross sales divided by distinct purchase invoices in this selection.")
    months = lines.assign(month=lines["invoice_datetime"].dt.to_period("M").dt.to_timestamp())
    monthly = months.pivot_table(index="month", columns="line_type", values="signed_amount",
                                 aggfunc="sum", fill_value=0).reindex(columns=["sale", "return"], fill_value=0)
    monthly["Net sales"] = monthly["sale"] + monthly["return"]
    monthly["Returns"] = -monthly["return"]
    left, right = st.columns([1.55, 1])
    with left:
        st.subheader("Monthly sales and returns")
        chart(px.line(monthly.reset_index(), x="month", y=["Net sales","Returns"], markers=True,
                      labels={"month":"Invoice month", "value":"Amount (£)", "variable":""},
                      color_discrete_sequence=[TEAL, CORAL]))
    with right:
        st.subheader("Net sales by country")
        country = lines.groupby("country")["signed_amount"].sum().nlargest(8).sort_values()
        chart(px.bar(country.reset_index(), x="signed_amount", y="country", orientation="h",
                     labels={"signed_amount":"Net sales (£)", "country":""}, color_discrete_sequence=[BLUE]))
    st.download_button("Download monthly totals", monthly[["Net sales", "Returns"]].to_csv(), "monthly_sales.csv")

def analytics():
    header("SQL analytics", "Compare products, customer activity, and markets.")
    selection = filtered_lines(analytics=True)
    if selection is None:
        return
    lines = selection[0]
    measure = st.selectbox("Revenue measure", ["Net sales", "Gross sales", "Returns"],
                           key="sales_measure", persist_state="session")
    sales = lines.loc[lines["line_type"].eq("sale")]
    merchandise = lines.loc[lines["is_merchandise"]]
    monthly = lines.assign(month=lines["invoice_datetime"].dt.to_period("M").dt.to_timestamp())
    amounts = monthly
    if measure == "Gross sales":
        amounts = monthly.loc[monthly["line_type"].eq("sale")]
    elif measure == "Returns":
        amounts = monthly.loc[monthly["line_type"].eq("return")].assign(signed_amount=lambda rows: -rows["signed_amount"])
    revenue = amounts.groupby("month")["signed_amount"].sum().reindex(sorted(monthly["month"].unique()), fill_value=0)
    revenue.name = f"{measure} (£)"
    orders = (
        monthly.loc[monthly["line_type"].eq("sale")]
        .groupby("month")["invoice_no"].nunique().reindex(revenue.index, fill_value=0)
        .rename("Purchase orders")
    )
    with st.expander("Monthly trends", expanded=True):
        left, right = st.columns(2)
        with left:
            st.subheader(f"Monthly {measure.lower()}")
            chart(px.line(revenue.reset_index(), x="month", y=revenue.name, markers=True,
                          labels={"month": "Invoice month"}, color_discrete_sequence=[TEAL]))
        with right:
            st.subheader("Monthly purchase orders")
            chart(px.bar(orders.reset_index(), x="month", y=orders.name,
                         labels={"month": "Invoice month"}, color_discrete_sequence=[BLUE]))
    product_tabs = st.tabs(["Products", "Customers", "Countries"])
    with product_tabs[0]:
        rank = st.radio("Rank products by", ["Net sales", "Units sold"], horizontal=True)
        if rank == "Net sales":
            values = merchandise.groupby("stock_code")["signed_amount"].sum()
        else:
            values = sales.loc[sales["is_merchandise"]].groupby("stock_code")["quantity"].sum()
        if values.empty:
            st.info("No eligible merchandise matches this selection.")
        else:
            top = values.nlargest(10).sort_values().rename(rank).reset_index()
            chart(px.bar(top, x=rank, y="stock_code", orientation="h",
                         labels={"stock_code":""}, color_discrete_sequence=[TEAL]))
            st.dataframe(top.iloc[::-1], hide_index=True)
    with product_tabs[1]:
        counts = sales.dropna(subset=["customer_id"]).groupby("customer_id")["invoice_no"].nunique()
        spend = lines.dropna(subset=["customer_id"]).groupby("customer_id")["signed_amount"].sum()
        repeat_rate = counts.gt(1).mean() if not counts.empty else None
        st.metric("Repeat buyers", f"{repeat_rate:.1%}" if repeat_rate is not None else "—",
                  help="Share of identified buyers with at least two purchase invoices in this selection.")
        table = counts.rename("Purchase orders").to_frame().join(spend.rename("Net spend (£)")).round(2)
        order = st.radio("Rank customers by", ["Net spend (£)", "Purchase orders"], horizontal=True)
        st.dataframe(table.sort_values(order, ascending=False).head(10).reset_index(), hide_index=True)
    with product_tabs[2]:
        buyers = sales.groupby("country")["customer_id"].nunique().rename("Identified buyers")
        results = lines.groupby("country")["signed_amount"].sum().rename("Net sales (£)").to_frame()
        results = results.join(buyers).fillna({"Identified buyers": 0}).sort_values("Net sales (£)", ascending=False)
        st.dataframe(results.round(2).reset_index(), hide_index=True)

def segmentation():
    header("Customer segmentation", "Look up purchase history and compare the three RFM groups.")
    customers = saved_report("customer_segments.csv", dtype={"CustomerID": str})
    profiles = saved_report("customer_segment_profiles.csv")
    profiles["Group"] = profiles["segment"].map(SEGMENT_LABELS)
    with st.expander("Filter customers"):
        groups = st.multiselect("RFM segment", list(SEGMENT_LABELS), format_func=SEGMENT_LABELS.get)
        recency = int(customers["recency_days"].max())
        days = st.slider("Days since last purchase", 0, recency, (0, recency), key="segment_recency")
        frequency = st.selectbox("Purchase frequency", ["Any frequency", "One-time buyers", "Repeat buyers"],
                                 key="segment_frequency")
        spend = st.number_input("Minimum net spend (£)", value=None, step=50.0, key="segment_spend")
    matches = customers["recency_days"].between(*days)
    if groups:
        matches &= customers["segment"].isin(groups)
    if frequency != "Any frequency":
        matches &= customers["frequency"].gt(1).eq(frequency == "Repeat buyers")
    if spend is not None:
        matches &= customers["monetary"].ge(spend)
    customers = customers.loc[matches]
    st.caption(f"{len(customers):,} matching buyers · Group medians below use the full historical profiles.")
    if customers.empty:
        st.info("No customers match these filters.")
        return
    customer = st.selectbox("Customer ID", sorted(customers["CustomerID"].unique()))
    row = customers.loc[customers["CustomerID"].eq(customer)].iloc[0]
    st.subheader(SEGMENT_LABELS.get(row["segment"], f"Segment {row['segment']}"))
    profile = profiles.loc[profiles["segment"].eq(row["segment"])].iloc[0]
    st.caption(
        f"This group's typical buyer last purchased {profile['median_days']:g} days before "
        f"the reference date, placed {profile['median_orders']:g} orders, and spent "
        f"£{profile['median_net_spend']:,.2f} net (group medians). "
        f"Recency reference date: {row['reference_date']}."
    )
    if row["segment"] == 2:
        st.caption(f"This small group has {profile['customers']:,} buyers and was sensitive to changes in the training sample.")
    a, b, c = st.columns(3)
    a.metric("Days since purchase", int(row["recency_days"]))
    b.metric("Purchase orders", int(row["frequency"]))
    c.metric("Net spend", f"£{row['monetary']:,.2f}")
    with st.expander("Experimental cluster reliability"):
        if st.checkbox("Calculate frozen-model distance flags", key="segment_shadow"):
            try:
                flags = segment_snapshot()
                st.dataframe(flags.loc[flags["CustomerID"].eq(customer)], hide_index=True)
                st.caption("Snapshot-relative distances and margins, not probabilities.")
            except (OSError, ValueError, RuntimeError, ImportError, KeyError):
                st.info("Reliability preview unavailable.")
    st.subheader("Customers per group")
    counts = customers["segment"].value_counts()
    filtered_profiles = profiles.assign(customers=profiles["segment"].map(counts).fillna(0).astype(int))
    chart(px.bar(filtered_profiles, x="Group", y="customers", color="Group",
                 color_discrete_sequence=[TEAL, BLUE, CORAL], labels={"Group":"", "customers":"Customers"}))
    st.dataframe(profiles.drop(columns="segment"), hide_index=True)

FORECAST_INPUTS = {
    "LSTM": "Uses the four most recent recorded weeks in order to estimate next-week sales.",
    "Random Forest": (
        "Uses sales last week and four weeks ago, the four-week average, "
        "and the month and week number being forecast."
    ),
    "Last week": "Repeats the most recent weekly sales total across the selected horizon.",
}


def demand():
    header("Demand forecasting", "Compare weekly sales with a saved model or the last-week baseline.")
    weekly = weekly_demand()
    history_sizes = weekly.groupby("StockCode")["units_sold"].size()
    eligible = weekly.loc[weekly["StockCode"].isin(history_sizes[history_sizes.ge(4)].index)]
    ranked = eligible.groupby("StockCode")["units_sold"].sum().sort_values(ascending=False)
    with st.expander("Filter forecast products"):
        sku = st.text_input("Find a stock code", key="forecast_sku").strip()
        band = st.radio("Historical weekly sales volume", ["All products", "Lower half", "Upper half"],
                        horizontal=True, key="forecast_volume")
        st.caption("Volume bands split eligible products at the median of their mean weekly units. Forecasts use the selected product’s full history.")
    if band != "All products":
        average = eligible.groupby("StockCode")["units_sold"].mean()
        selected_band = average.gt(average.median()).eq(band == "Upper half")
        ranked = ranked.loc[ranked.index.isin(average.index[selected_band])]
    if sku:
        ranked = ranked.loc[ranked.index.str.contains(sku, case=False, regex=False)]
    if ranked.empty:
        st.info("No eligible products match these filters.")
        return
    a, b, c = st.columns([1.1, 1, 1])
    product = a.selectbox("Product stock code", ranked.index)
    method = b.selectbox("Forecast model", ["LSTM", "Random Forest", "Last week"])
    horizon = c.slider("Forecast weeks", 1, 8, 1)
    history = eligible.loc[eligible["StockCode"].eq(product)].sort_values("week_start")
    api_url = os.getenv("RETAIL_FORECAST_API_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        with st.spinner("Calculating forecast..."):
            try:
                response = requests.post(
                    f"{api_url}/predict",
                    json={"stock_code": product, "model": method, "weeks": horizon},
                    timeout=(2, 60),
                )
            except requests.ConnectionError:
                future = forecast(history, method, horizon)
                predicted_at = datetime.now(timezone.utc)
                st.caption("Forecast source: local model. FastAPI could not be reached.")
            else:
                response.raise_for_status()
                result = response.json()
                predicted_at = pd.Timestamp(result["predicted_at"]).to_pydatetime()
                future = pd.DataFrame(result["predictions"])
                future["week_start"] = pd.to_datetime(future["week_start"])
                st.caption(f"Forecast source: FastAPI · {result['model_version']}")
    except (requests.RequestException, OSError, ImportError, ValueError, KeyError) as error:
        st.error(f"Forecast unavailable: {type(error).__name__}.")
        return

    latest = st.session_state.setdefault("latest_forecasts", {})
    latest[method] = predicted_at.astimezone(timezone.utc).strftime("%d %b %Y %H:%M:%S")
    origin = future["week_start"].min() - pd.Timedelta(weeks=1)
    record_forecast(st.session_state.setdefault("forecast_log", {}), product, method, origin, future)
    recent = history.tail(16)
    fig = go.Figure()
    fig.add_scatter(x=recent["week_start"], y=recent["units_sold"], name="Recorded", mode="lines+markers",
                    line=dict(color=TEAL))
    joined = pd.concat([recent[["week_start", "units_sold"]].tail(1), future])
    fig.add_scatter(x=joined["week_start"], y=joined["units_sold"], name="Forecast", mode="lines+markers",
                    line=dict(color=CORAL, dash="dash"))
    fig.update_layout(yaxis_title="Weekly units")
    chart(fig, alt="Recorded weekly sales followed by estimated sales for the selected product")
    st.dataframe(
        future.assign(units_sold=future["units_sold"].round(1)).rename(
            columns={"week_start": "Week starting", "units_sold": "Forecast units"},
        ), hide_index=True, alt="Estimated sales by week for the selected product",
    )
    with st.expander("How this forecast works"):
        st.write(FORECAST_INPUTS[method])
        if method != "Last week" and horizon > 1:
            st.caption("After week one, the model feeds its earlier estimates into later weeks.")
        st.caption("The forecast estimates recorded sales. The source has no live stock or promotion data.")
    with st.expander("Compare forecast models"):
        if st.checkbox("Show forecasts side by side", key="forecast_comparison"):
            try:
                comparison = go.Figure()
                comparison.add_scatter(x=recent["week_start"], y=recent["units_sold"],
                                       name="Recorded sales", mode="lines+markers")
                dates = future["week_start"]
                for name in FORECAST_INPUTS:
                    prediction = forecast(history, name, horizon)
                    comparison.add_scatter(x=prediction["week_start"], y=prediction["units_sold"],
                                           name=name, mode="lines+markers")
                comparison.add_scatter(x=dates, y=[history["units_sold"].tail(4).mean()] * horizon,
                                       name="Four-week moving average", mode="lines+markers")
                comparison.update_layout(yaxis_title="Weekly units")
                chart(comparison, alt="Recent sales and four forecasts for the selected product")
                st.caption("Comparison runs locally. The moving average repeats the mean of the latest four recorded weeks.")
            except (OSError, ValueError, RuntimeError, ImportError, KeyError):
                st.info("Model comparison is unavailable.")
    with st.expander("Adaptive intelligence — shadow evaluation"):
        if st.checkbox("Compare frozen-model candidates", key="forecast_shadow"):
            try:
                st.dataframe(forecast_preview(history, horizon), hide_index=True)
                policy = historical_policy()
                st.dataframe(pd.DataFrame(policy["metrics"]).T, hide_index=False)
                if horizon == 1:
                    coverage = policy["metrics"]["ensemble"]["coverage"]
                    st.caption(f"The 90% interval covered {coverage:.1%} of historical one-week assessment outcomes.")
                st.caption("Exploratory only. The one-week ensemble and interval use separate historical selection/calibration weeks. Previously inspected data is not independent validation. Production forecasts are unchanged.")
            except (OSError, ValueError, RuntimeError, ImportError, KeyError):
                st.info("Shadow forecast unavailable.")
    st.subheader("Historical error at one week" if horizon == 1 else f"Historical error at week {horizon}")
    scores = saved_report("forecast_horizon_metrics.csv")
    scores = scores.loc[scores["horizon"].eq(horizon) & scores["volume_group"].eq("all")]
    selected = scores.loc[scores["model"].eq(method)].iloc[0]
    st.write(f"**{method}** averaged **{selected['mae']:.2f} units** of absolute error "
             f"across {selected['samples']:,} test predictions at this horizon.")
    st.dataframe(
        scores[["model", "samples", "mae", "rmse"]].sort_values("mae").round(2).rename(columns={
            "model": "Model", "samples": "Test predictions",
            "mae": "MAE (units)", "rmse": "RMSE (units)",
        }), hide_index=True, alt="Historical forecast errors by model at the selected horizon",
    )
    st.caption("MAE is the average absolute miss. RMSE gives larger misses more weight. "
               "These scores summarize many products. Individual forecasts can vary.")
    return product, horizon, method

def recommendations():
    header("Product recommendations", "See suggestions and the purchase patterns behind them.")
    saved = saved_report("customer_recommendations.csv", dtype={"customer_id": str, "stock_code": str})
    with st.expander("Filter suggestions"):
        segments = st.multiselect("Customer segment", list(SEGMENT_LABELS), format_func=SEGMENT_LABELS.get)
        search = st.text_input("Suggested product name or stock code", key="recommendation_sku").strip()
        minimum = st.number_input("Minimum shared baskets", min_value=0, value=0, step=1,
                                  help="Applies to co-purchase suggestions using the saved model’s training baskets.")
    customer_ids = saved["customer_id"].unique()
    if segments:
        customers = saved_report("customer_segments.csv", dtype={"CustomerID": str})
        customer_ids = sorted(set(customer_ids) & set(customers.loc[customers["segment"].isin(segments), "CustomerID"]))
    else:
        customer_ids = ["New customer", *sorted(customer_ids)]
    if not len(customer_ids):
        st.info("No recommendation customers match these segments.")
        return
    a, b = st.columns([2, 1])
    customer = a.selectbox("Customer", customer_ids)
    count = b.slider("Recommendations to show", 1, 10, 5)
    if customer == "New customer":
        rows = saved_report("popular_products.csv", dtype={"stock_code": str})
        st.caption("New customers see products that appeared most often in recorded purchase baskets.")
    else:
        rows = saved.loc[saved["customer_id"].eq(customer)].sort_values("rank")
    if search:
        rows = rows.loc[rows["stock_code"].str.contains(search, case=False, regex=False)
                        | rows["description"].str.contains(search, case=False, regex=False, na=False)]
    if minimum:
        rows = rows.loc[rows["method"].eq("co_purchase")]
        sources = rows["reason"].str.extract(r"^Often bought in the same basket as (\S+)$", expand=False)
        counts = shared_basket_counts(tuple(zip(sources, rows["stock_code"])))
        rows = rows.loc[pd.Series(counts, index=rows.index).ge(minimum)]
    if rows.empty:
        st.info("No published suggestions match these filters.")
    shown = rows[["stock_code", "description", "method", "reason"]].head(count).copy()
    linked = shown["method"].eq("co_purchase")
    fallback = shown["method"].eq("popularity")
    shown["Past purchase"] = shown["reason"].where(linked).str.extract(
        r"^Often bought in the same basket as (\S+)$", expand=False,
    ).fillna("—")
    shown.loc[linked & shown["Past purchase"].ne("—"), "reason"] = (
        "Often bought together with this past purchase."
    )
    if customer != "New customer":
        shown.loc[fallback, "reason"] = "A popular product the customer has not bought."
    shown["method"] = shown["method"].replace({
        "co_purchase": "Bought together", "popularity": "Popularity fallback",
    })
    shown = shown.rename(columns={
        "stock_code": "Stock code", "description": "Product", "method": "Source", "reason": "Why it appears",
    })
    st.dataframe(
        shown[["Stock code", "Product", "Source", "Past purchase", "Why it appears"]],
        hide_index=True, alt="Ranked product suggestions with their source and supporting past purchase",
    )
    st.caption("The source records historical sales and does not include live inventory.")
    with st.expander("Experimental recommendation reranking"):
        if st.checkbox("Preview candidate ranking", key="recommendation_shadow"):
            try:
                st.dataframe(pd.DataFrame(recommendation_preview(customer)).head(count), hide_index=True)
                st.write(recommendation_audit())
                st.caption("Frozen-artifact candidate only; published ranking remains unchanged.")
            except (OSError, ValueError, RuntimeError, ImportError, KeyError):
                st.info("Candidate ranking unavailable.")

MODEL_FILES = {
    "K-Means": ("customer_kmeans_v1.joblib",),
    "Random Forest": ("weekly_random_forest_v1.joblib",),
    "LSTM": ("weekly_lstm_v1.keras", "weekly_lstm_scaler_v1.joblib"),
    "Co-purchase": ("product_recommender_v1.joblib",),
}


def monitoring():
    header("Model monitoring", "Review model versions, saved evaluation scores, and forecast dates.")
    forecast_scores = saved_report("lstm_test_metrics.csv")
    rec = saved_report("recommender_test_metrics.csv").query("group == 'all'")
    clusters = saved_report("customer_cluster_scores.csv")
    registry = saved_report("model_training_dates.csv")
    today = datetime.now(timezone.utc).date()
    st.subheader("Data and model freshness")
    try:
        weekly = weekly_demand()
    except (OSError, ValueError):
        weekly = pd.DataFrame(columns=["StockCode", "week_start", "units_sold"])
    last_week = weekly["week_start"].max()
    last_date = (last_week + pd.Timedelta(days=6)).date() if pd.notna(last_week) else None
    age, status = freshness(last_date, today, DATA_MAX_AGE_DAYS)
    if last_date is None:
        st.warning("Weekly sales snapshot is missing, empty, or invalid.")
    else:
        st.write(f"**Weekly sales snapshot: {status}.** The last complete week ended "
                 f"{last_date:%d %b %Y} ({age:,} days ago).")
    st.caption(f"Weekly sales are flagged after {DATA_MAX_AGE_DAYS} days. "
               f"Model training dates are flagged after {MODEL_MAX_AGE_DAYS} days. "
               "The project uses a historical sales snapshot.")

    model_ages = []
    for name, value in zip(registry["Model"], registry["Training date"]):
        date = pd.to_datetime(value, errors="coerce")
        age, status = freshness(date.date() if pd.notna(date) else None, today, MODEL_MAX_AGE_DAYS)
        if name == "Last week":
            status = "No training required"
        elif any(not (ARTIFACTS / filename).is_file() for filename in MODEL_FILES.get(name, ())):
            status = "Artifact missing"
        model_ages.append((age, status))
    registry[["Days since training", "Status"]] = pd.DataFrame(model_ages, index=registry.index)
    latest = st.session_state.get("latest_forecasts", {})
    registry["Latest prediction (UTC)"] = registry["Model"].map(latest).fillna("No forecast in this session")
    with st.expander("Filter monitoring"):
        versions = st.multiselect("Model version", sorted(registry["Version"].unique()))
        statuses = st.multiselect("Training freshness", sorted(registry["Status"].unique()))
        shift_filter = st.selectbox("Input shift status", ["All measurements", "Shift flagged", "Within threshold"])
        horizon = st.slider("Evaluation horizon (weeks)", 1, 8, 1, key="monitor_horizon")
    if versions:
        registry = registry.loc[registry["Version"].isin(versions)]
    if statuses:
        registry = registry.loc[registry["Status"].isin(statuses)]
    st.dataframe(registry, hide_index=True, alt="Model versions, training dates and freshness status")

    st.subheader("Sales input shifts")
    windows = saved_report("backtest_windows.csv", parse_dates=["train_end"])
    shift = input_shift(weekly, windows["train_end"].max())
    if shift is None:
        st.info("Input shift needs two separate four-week histories for the same products.")
    else:
        st.caption(f"Matched {shift['products']:,} products across four-week histories ending "
                   f"{shift['baseline_end']:%d %b %Y} and {shift['recent_end']:%d %b %Y}. "
                   "The earlier window ends at the final LSTM training cutoff.")
        shown_shifts = 0
        for label, before, after, flagged in (
            ("Weekly units per product", f"{shift['baseline_mean']:.2f}", f"{shift['recent_mean']:.2f}",
             shift["volume_alert"]),
            ("Zero-sales weeks", f"{shift['baseline_zero']:.1%}", f"{shift['recent_zero']:.1%}",
             shift["zero_alert"]),
        ):
            state = "Shift flagged" if flagged else "Within threshold"
            if shift_filter in ("All measurements", state):
                st.write(f"**{label}** · {before} → {after} · {state}")
                shown_shifts += 1
        if not shown_shifts:
            st.info("No measurements match this shift status.")
        st.caption("Thresholds are a 25% relative change in mean sales or a 10 percentage-point change "
                   "in zero-sales share. A shift does not measure forecast accuracy.")

    st.subheader("Session forecasts vs recorded sales")
    log = st.session_state.get("forecast_log", {})
    measured, pending = score_forecasts(log, weekly)
    if measured.empty:
        st.info("No saved forecasts in this session have matching recorded sales yet.")
    else:
        st.dataframe(
            measured.round(2).rename(columns={"predictions": "Matched predictions", "mae": "MAE (units)",
                                               "bias": "Bias (units)"}),
            hide_index=True, alt="Errors for session forecasts with recorded sales",
        )
    st.caption(f"{pending:,} session forecasts are waiting for recorded sales. Forecasts are kept in this browser session.")
    with st.expander("Historical forecast interval coverage"):
        if st.button("Show one-week interval coverage", key="monitor_interval_coverage"):
            try:
                coverage = historical_policy()["metrics"]["ensemble"]["coverage"]
                st.write(f"The experimental 90% interval covered {coverage:.1%} of historical one-week outcomes.")
                st.caption("This interval was evaluated for one week on the historical snapshot.")
            except (OSError, ValueError, RuntimeError, ImportError, KeyError):
                st.info("Interval coverage is unavailable.")

    st.subheader("Historical evaluation")
    predictions = saved_report("lstm_test_predictions.csv", parse_dates=["week_start"])
    first, last = predictions["week_start"].min(), predictions["week_start"].max()
    st.caption(f"Forecast evaluation weeks: {first:%d %b %Y} to {last:%d %b %Y}.")
    with st.expander("Weekly forecast quality | one-week holdout"):
        st.caption("Historical replay. Review weeks when LSTM mean absolute error exceeds the last-week baseline. Lower MAE is better.")
        try:
            snapshot = predictions.assign(week_start=predictions.week_start.dt.strftime("%Y-%m-%d")).to_dict("records")
            quality = monitor(snapshot, snapshot)
        except (ValueError, TypeError, KeyError) as error:
            st.error(f"Cannot evaluate this forecast snapshot: {error}")
        else:
            st.caption("Population stability index (PSI) compares each week with the pooled holdout. A value of 0.20 or higher flags a distribution shift for review. This is a retrospective comparison.")
            checks = quality["weekly"]
            flagged = sum(row["review"] for row in checks.values())
            message = f"{flagged} of {len(checks)} weeks need review across {quality['count']:,} product-weeks."
            if flagged:
                st.warning(message)
            else:
                st.success(message)
            st.dataframe(pd.DataFrame([
                {"Week": week, "Products": row["count"],
                 **{name.replace("_", " ").title() + " MAE": round(score["mae"], 2)
                    for name, score in row["metrics"].items()},
                 "Demand PSI": round(row["psi"]["last_week"], 4),
                 "Forecast PSI": round(row["psi"]["lstm"], 4),
                 "Shift": "Review" if row["drift"] else "OK",
                 "Error": "Review" if row["review"] else "OK"}
                for week, row in checks.items()
            ]), hide_index=True)
    left, right = st.columns(2)
    with left:
        st.subheader("Forecast errors")
        if horizon != 1:
            forecast_scores = saved_report("forecast_horizon_metrics.csv").query("horizon == @horizon and volume_group == 'all'")
            st.caption(f"Historical backtest for forecast week {horizon}.")
        scores = forecast_scores.melt(id_vars="model", value_vars=["mae","rmse"], var_name="Metric")
        chart(px.bar(scores, x="model", y="value", color="Metric", barmode="group",
                     labels={"model":"", "value":"Units"}, color_discrete_sequence=[TEAL, BLUE]),
              alt="Historical forecast errors in units, grouped by model")
    with right:
        st.subheader("Recommendation scores")
        rec_scores = rec.melt(id_vars="method", value_vars=["precision_at_10","recall_at_10"], var_name="Metric")
        chart(px.bar(rec_scores, x="method", y="value", color="Metric", barmode="group",
                     labels={"method":"", "value":"Score"}, color_discrete_sequence=[TEAL, CORAL]),
              alt="Historical precision and recall by recommendation method")
    best = clusters.loc[clusters["silhouette"].idxmax()]
    st.metric("Best K-Means silhouette", f"{best['silhouette']:.3f}", help=f"{int(best['clusters'])} clusters.")

def mysql_reports():
    header("MySQL reports", "Run a read-only MySQL report through FastAPI and MCP.")
    if os.getenv("RETAIL_MCP_ENABLED") != "1":
        st.info("MySQL reports are available when the local MCP connection is configured.")
        return

    reports = {"Monthly net sales": "monthly-sales", "Top products": "top-products"}
    report = st.selectbox("Report", list(reports))
    if not st.button("Run report"):
        return

    api_url = os.getenv("RETAIL_FORECAST_API_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        response = requests.get(f"{api_url}/reports/{reports[report]}", timeout=(3, 25))
        response.raise_for_status()
        result = response.json()
    except (requests.RequestException, ValueError):
        st.error("MySQL report unavailable. Check FastAPI and the local MySQL connection.")
        return

    st.caption(f"Source: {result['source']}")
    st.dataframe(result["rows"], hide_index=True, column_config={
        "net_sales": st.column_config.NumberColumn("Net sales (£)", format="%.2f"),
    })


with st.sidebar:
    st.markdown("## Retail Intelligence")
    selected = st.radio("Pages", PAGES, key="retail_page", label_visibility="collapsed")
    st.divider()
    st.caption("Online Retail · 2010–2011")

forecast_context = None
try:
    forecast_context = dict(zip(PAGES, (overview, analytics, segmentation, demand, recommendations, monitoring, mysql_reports)))[selected]()
except FileNotFoundError:
    st.error("A project data or model file is missing. Run the corresponding project notebook first.")

st.divider()
st.caption("By Alok", text_alignment="center")
launcher(forecast_context)
