"""Uber Operations Dashboard — Streamlit front end over Snowflake.

Run:  streamlit run app.py
(On Windows with the project's venv:  .\\venv\\Scripts\\streamlit run app.py)
"""
from __future__ import annotations

import streamlit as st

import charts
import data
import theme as T

st.set_page_config(page_title="Uber Operations", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(T.CSS, unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Connection guard — load options up front so a bad connection fails clearly.
# --------------------------------------------------------------------------- #
try:
    lo, hi = data.date_bounds()
    all_vehicles = data.vehicle_types()
except Exception as exc:  # noqa: BLE001
    st.error(
        "Couldn't reach Snowflake. Check that your `.env` has valid "
        "`SNOWFLAKE_*` credentials and that the warehouse is running.\n\n"
        f"Details: {exc}"
    )
    st.stop()


# --------------------------------------------------------------------------- #
# Sidebar — global filters
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.markdown("#### Filters")
    date_range = st.date_input("Date range", value=(lo, hi),
                               min_value=lo, max_value=hi)
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start, end = date_range
    else:  # user mid-selection picked a single day
        start = end = date_range if not isinstance(date_range, (list, tuple)) \
            else date_range[0]

    vehicles = st.multiselect("Vehicle type", options=all_vehicles, default=[],
                              placeholder="All vehicle types")

    st.divider()
    if st.button("Refresh data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption("Data cached for 10 minutes. Refresh to pull the latest from "
               "Snowflake.")


# --------------------------------------------------------------------------- #
# Header
# --------------------------------------------------------------------------- #
head_l, head_r = st.columns([3, 1])
with head_l:
    st.markdown('<p class="dash-title">Uber Operations Dashboard</p>',
                unsafe_allow_html=True)
    st.markdown(
        f'<p class="dash-sub">Ride bookings &middot; {start:%d %b %Y} '
        f'&ndash; {end:%d %b %Y}</p>', unsafe_allow_html=True)
with head_r:
    st.markdown(
        '<div style="text-align:right;margin-top:6px;">'
        '<span class="live-pill"><span class="live-dot"></span>'
        'Live &middot; Snowflake</span></div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# KPI scorecard
# --------------------------------------------------------------------------- #
k = data.kpis(start, end, vehicles)
total = float(k["total"]) or 1.0
completion = float(k["completed"]) / total
cancellation = float(k["cancelled"]) / total

cards = [
    T.kpi_card("Revenue", T.fmt_money(k["revenue"]),
               f"Completed rides &middot; {T.fmt_money(k['avg_fare'], compact=False)} avg fare",
               accent=T.GREEN),
    T.kpi_card("Total bookings", T.fmt_int(k["total"]),
               "All booking attempts", accent=T.INK),
    T.kpi_card("Completion rate", T.fmt_pct(completion),
               f"{T.fmt_int(k['completed'])} completed", accent=T.GREEN),
    T.kpi_card("Cancellation rate", T.fmt_pct(cancellation),
               f"{T.fmt_int(k['cancelled'])} driver + customer", accent=T.RED),
    T.kpi_card("Avg customer rating",
               f"{float(k['cust_rating']):.2f} <span style='font-size:15px;color:#6B7280'>/ 5</span>",
               f"Driver {float(k['driver_rating']):.2f} / 5", accent=T.AMBER),
]
for col, html in zip(st.columns(5), cards):
    col.markdown(html, unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Revenue trend (hero chart, full width)
# --------------------------------------------------------------------------- #
st.markdown('<div class="section">Revenue</div>', unsafe_allow_html=True)
st.markdown(T.chart_header(
    "Monthly revenue",
    "Sum of completed-ride fares, by booking month."),
    unsafe_allow_html=True)
st.plotly_chart(charts.revenue_trend(data.revenue_by_month(start, end, vehicles)),
                use_container_width=True, config={"displayModeBar": False})

rev_l, rev_r = st.columns(2)
with rev_l:
    st.markdown(T.chart_header("Revenue by vehicle type",
                               "Completed rides only."), unsafe_allow_html=True)
    st.plotly_chart(
        charts.revenue_by_vehicle(data.revenue_by_vehicle(start, end, vehicles)),
        use_container_width=True, config={"displayModeBar": False})
with rev_r:
    st.markdown(T.chart_header("Top pickup locations",
                               "Ride volume across all statuses."),
                unsafe_allow_html=True)
    st.plotly_chart(charts.top_pickups(data.top_pickups(start, end, vehicles)),
                    use_container_width=True, config={"displayModeBar": False})


# --------------------------------------------------------------------------- #
# Operations
# --------------------------------------------------------------------------- #
st.markdown('<div class="section">Operations</div>', unsafe_allow_html=True)
ops_l, ops_r = st.columns(2)
with ops_l:
    st.markdown(T.chart_header("Booking outcomes",
                               "Share of every booking attempt by final status."),
                unsafe_allow_html=True)
    st.plotly_chart(
        charts.booking_outcomes(data.status_breakdown(start, end, vehicles)),
        use_container_width=True, config={"displayModeBar": False})
with ops_r:
    st.markdown(T.chart_header("Demand by hour of day",
                               "Booking attempts across the 24-hour clock."),
                unsafe_allow_html=True)
    st.plotly_chart(
        charts.demand_by_hour(data.demand_by_hour(start, end, vehicles)),
        use_container_width=True, config={"displayModeBar": False})


# --------------------------------------------------------------------------- #
# Detail (secondary, kept tucked away to honour "less is more")
# --------------------------------------------------------------------------- #
with st.expander("More breakdowns — cancellations, payments, ratings"):
    d1, d2 = st.columns(2)
    with d1:
        st.markdown(T.chart_header("Why rides are cancelled",
                                   "Top reasons, driver vs. customer."),
                    unsafe_allow_html=True)
        st.plotly_chart(
            charts.cancellation_reasons(
                data.cancellation_reasons(start, end, vehicles)),
            use_container_width=True, config={"displayModeBar": False})
    with d2:
        st.markdown(T.chart_header("Payment mix",
                                   "Completed rides by payment method."),
                    unsafe_allow_html=True)
        st.plotly_chart(
            charts.payment_mix(data.payment_mix(start, end, vehicles)),
            use_container_width=True, config={"displayModeBar": False})

    st.markdown(T.chart_header("Average ratings by vehicle type",
                               "Completed rides. Scale 0\u20135."),
                unsafe_allow_html=True)
    st.plotly_chart(
        charts.ratings_by_vehicle(data.ratings_by_vehicle(start, end, vehicles)),
        use_container_width=True, config={"displayModeBar": False})

st.caption(f"Source: Snowflake &middot; {data.TABLE} &middot; revenue figures "
           f"are completed-ride fares in {T.CURRENCY}.")
