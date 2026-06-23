# Uber Operations Dashboard

A Streamlit dashboard that reads aggregated metrics directly from your Snowflake
table (`UBER_DATA_PIPELINE.UBER_DATA.UBER_TRIPS`) and presents them as an
enterprise-style operations + revenue view.

## Files

| File | Job |
|---|---|
| `app.py` | Layout, filters, KPI scorecard, chart placement |
| `data.py` | Snowflake connection + cached aggregation queries |
| `charts.py` | Plotly figure builders |
| `theme.py` | Colours, number formatting, chart styling, CSS |
| `.streamlit/config.toml` | Streamlit theme |
| `requirements.txt` | Dependencies |

## Setup

1. Drop these files into your project folder (next to your existing `.env`).
2. Install dependencies into your venv:

   ```
   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Run it:

   ```
   .\venv\Scripts\streamlit run app.py
   ```

It reuses the **same `.env`** your pipeline already uses
(`SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, `SNOWFLAKE_ACCOUNT`,
`SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE`, `SNOWFLAKE_SCHEMA`).

## What's on screen

- **Scorecard:** Revenue, Total bookings, Completion rate, Cancellation rate,
  Avg customer rating.
- **Revenue:** monthly revenue trend, revenue by vehicle type, top pickup locations.
- **Operations:** booking outcomes by status, demand by hour of day.
- **More breakdowns (expander):** cancellation reasons (driver vs. customer),
  payment mix, ratings by vehicle.

## Decisions worth knowing

- **Revenue = completed-ride fares only.** Cancelled / no-driver / incomplete
  bookings are excluded so the headline number is realised revenue, not attempted.
- **Cancellation rate = (driver + customer cancellations) / all bookings.**
  "No driver found" and "incomplete" are tracked separately in the outcomes chart
  rather than folded into cancellations.
- **Aggregation runs in Snowflake.** Every chart is a small `GROUP BY`; the app
  never pulls 150k raw rows into pandas.
- **Time series uses the real `DATE` column** (`DATE_TRUNC('month', ...)`), not
  the `Month` text column — sorting month *names* alphabetically is a common bug.
- **Currency** defaults to `₹` (the NCR/Delhi dataset is in INR). Change the one
  `CURRENCY` constant at the top of `theme.py` if needed.

## If a query errors on column names

The queries assume the table was created with **unquoted** identifiers, so
Snowflake stored them UPPERCASE. `DATE`, `TIME`, and `MONTH` are reserved words
and are double-quoted in the SQL. If you created the table with quoted
mixed-case names, run `SELECT * FROM UBER_TRIPS LIMIT 1;` to see the exact
casing and adjust the identifiers in `data.py`.

## Next: the chatbot

`data.py` is the shared data layer. For the LangChain step you can either reuse
`data.connect()` or point a SQLAlchemy URI at the same warehouse:

```
snowflake://<user>:<password>@<account>/UBER_DATA_PIPELINE/UBER_DATA?warehouse=COMPUTE_WH
```

Then `SQLDatabase.from_uri(...)` + a SQL agent gives you the plain-English query
interface over the same 150k rows.
