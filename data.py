"""Data access layer: Snowflake connection + cached aggregation queries.

Design notes
------------
* All aggregation happens in Snowflake. We never pull 150k raw rows into pandas;
  every function returns a small grouped result. This is fast and is the correct
  warehouse pattern.
* The connection is created once (`st.cache_resource`) and query results are
  cached for 10 minutes (`st.cache_data`). Hit "Refresh data" in the app to clear.
* This module is intentionally self-contained so the upcoming LangChain chatbot
  can import the same `connect()` / engine config instead of re-implementing it.

Column casing: this assumes the table was created with unquoted identifiers,
so Snowflake stores them UPPERCASE (BOOKING_ID, VEHICLE_TYPE, ...). DATE, TIME
and MONTH are reserved words and are double-quoted. If you created the table
with quoted mixed-case names, adjust the identifiers below.
"""
from __future__ import annotations

import os

import pandas as pd
import snowflake.connector
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

TABLE = "UBER_DATA_PIPELINE.UBER_DATA.UBER_TRIPS"


# --------------------------------------------------------------------------- #
# Connection + query primitives
# --------------------------------------------------------------------------- #
@st.cache_resource(show_spinner=False)
def connect():
    """One reusable Snowflake connection. Reused by the future chatbot too."""
    return snowflake.connector.connect(
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
        database=os.getenv("SNOWFLAKE_DATABASE", "UBER_DATA_PIPELINE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA", "UBER_DATA"),
        client_session_keep_alive=True,
    )


@st.cache_data(ttl=600, show_spinner=False)
def run(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Execute a query and return a DataFrame with lower-cased columns.

    Uses the fast Arrow path (`fetch_pandas_all`) when available and falls back
    to a plain cursor fetch if the pandas/pyarrow extra is not installed.
    """
    conn = connect()
    cur = conn.cursor()
    try:
        cur.execute(sql, params or {})
        try:
            df = cur.fetch_pandas_all()
        except Exception:
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description]
            df = pd.DataFrame(rows, columns=cols)
    finally:
        cur.close()
    df.columns = [c.lower() for c in df.columns]
    # Decimal -> float so charts and formatting behave predictably.
    for c in df.columns:
        if df[c].dtype == "object":
            df[c] = pd.to_numeric(df[c], errors="ignore")
    return df


def _where(start, end, vehicles: list[str]) -> tuple[str, dict]:
    """Build a parameterised WHERE clause shared by every query."""
    clauses = ['"DATE" BETWEEN %(start)s AND %(end)s']
    params: dict = {"start": str(start), "end": str(end)}
    if vehicles:
        keys = []
        for i, v in enumerate(vehicles):
            k = f"v{i}"
            keys.append(f"%({k})s")
            params[k] = v
        clauses.append(f"VEHICLE_TYPE IN ({', '.join(keys)})")
    return " AND ".join(clauses), params


# --------------------------------------------------------------------------- #
# Filter option queries (cached longer; they rarely change)
# --------------------------------------------------------------------------- #
@st.cache_data(ttl=3600, show_spinner=False)
def date_bounds():
    df = run(f'SELECT MIN("DATE") AS lo, MAX("DATE") AS hi FROM {TABLE}')
    return df["lo"].iloc[0], df["hi"].iloc[0]


@st.cache_data(ttl=3600, show_spinner=False)
def vehicle_types() -> list[str]:
    df = run(f"SELECT DISTINCT VEHICLE_TYPE FROM {TABLE} "
             f"WHERE VEHICLE_TYPE IS NOT NULL ORDER BY 1")
    return df["vehicle_type"].tolist()


# --------------------------------------------------------------------------- #
# Headline KPIs (one round-trip)
# --------------------------------------------------------------------------- #
def kpis(start, end, vehicles):
    w, p = _where(start, end, vehicles)
    sql = f"""
        SELECT
            COUNT(*)                                                   AS total,
            SUM(IFF(BOOKING_STATUS = 'Completed', 1, 0))               AS completed,
            SUM(IFF(BOOKING_STATUS IN ('Cancelled by Driver',
                                       'Cancelled by Customer'), 1, 0)) AS cancelled,
            SUM(IFF(BOOKING_STATUS = 'Completed', BOOKING_VALUE, 0))    AS revenue,
            AVG(IFF(BOOKING_STATUS = 'Completed', BOOKING_VALUE, NULL)) AS avg_fare,
            AVG(CUSTOMER_RATING)                                       AS cust_rating,
            AVG(DRIVER_RATINGS)                                        AS driver_rating,
            AVG(IFF(BOOKING_STATUS = 'Completed', RIDE_DISTANCE, NULL)) AS avg_distance
        FROM {TABLE}
        WHERE {w}
    """
    return run(sql, p).iloc[0]


# --------------------------------------------------------------------------- #
# Chart queries
# --------------------------------------------------------------------------- #
def status_breakdown(start, end, vehicles):
    w, p = _where(start, end, vehicles)
    return run(f"SELECT BOOKING_STATUS AS status, COUNT(*) AS n "
               f"FROM {TABLE} WHERE {w} GROUP BY 1 ORDER BY 2 DESC", p)


def revenue_by_month(start, end, vehicles):
    w, p = _where(start, end, vehicles)
    return run(f"""
        SELECT DATE_TRUNC('month', "DATE")                          AS month,
               SUM(IFF(BOOKING_STATUS = 'Completed', BOOKING_VALUE, 0)) AS revenue,
               SUM(IFF(BOOKING_STATUS = 'Completed', 1, 0))            AS rides
        FROM {TABLE} WHERE {w}
        GROUP BY 1 ORDER BY 1
    """, p)


def revenue_by_vehicle(start, end, vehicles):
    w, p = _where(start, end, vehicles)
    return run(f"""
        SELECT VEHICLE_TYPE AS vehicle,
               SUM(BOOKING_VALUE) AS revenue,
               COUNT(*)           AS rides
        FROM {TABLE}
        WHERE {w} AND BOOKING_STATUS = 'Completed'
        GROUP BY 1 ORDER BY 2 DESC
    """, p)


def demand_by_hour(start, end, vehicles):
    w, p = _where(start, end, vehicles)
    return run(f"""
        SELECT HOUR_OF_DAY AS hour,
               COUNT(*)                                    AS bookings,
               SUM(IFF(BOOKING_STATUS = 'Completed', 1, 0)) AS completed
        FROM {TABLE} WHERE {w}
        GROUP BY 1 ORDER BY 1
    """, p)


def cancellation_reasons(start, end, vehicles):
    w, p = _where(start, end, vehicles)
    return run(f"""
        SELECT 'Driver' AS party, DRIVER_CANCELLATION_REASON AS reason, COUNT(*) AS n
        FROM {TABLE}
        WHERE {w} AND BOOKING_STATUS = 'Cancelled by Driver'
              AND DRIVER_CANCELLATION_REASON IS NOT NULL
        GROUP BY 1, 2
        UNION ALL
        SELECT 'Customer', REASON_FOR_CANCELLING_BY_CUSTOMER, COUNT(*)
        FROM {TABLE}
        WHERE {w} AND BOOKING_STATUS = 'Cancelled by Customer'
              AND REASON_FOR_CANCELLING_BY_CUSTOMER IS NOT NULL
        GROUP BY 1, 2
        ORDER BY n DESC
    """, p)


def top_pickups(start, end, vehicles, limit: int = 10):
    w, p = _where(start, end, vehicles)
    return run(f"""
        SELECT PICKUP_LOCATION AS location, COUNT(*) AS n
        FROM {TABLE}
        WHERE {w} AND PICKUP_LOCATION IS NOT NULL
        GROUP BY 1 ORDER BY 2 DESC LIMIT {int(limit)}
    """, p)


def payment_mix(start, end, vehicles):
    w, p = _where(start, end, vehicles)
    return run(f"""
        SELECT PAYMENT_METHOD AS method, COUNT(*) AS n
        FROM {TABLE}
        WHERE {w} AND BOOKING_STATUS = 'Completed'
              AND PAYMENT_METHOD IS NOT NULL
        GROUP BY 1 ORDER BY 2 DESC
    """, p)


def ratings_by_vehicle(start, end, vehicles):
    w, p = _where(start, end, vehicles)
    return run(f"""
        SELECT VEHICLE_TYPE AS vehicle,
               AVG(CUSTOMER_RATING) AS customer,
               AVG(DRIVER_RATINGS)  AS driver
        FROM {TABLE}
        WHERE {w} AND BOOKING_STATUS = 'Completed'
        GROUP BY 1 ORDER BY 1
    """, p)
