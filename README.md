# Uber Data Pipeline

End-to-end data pipeline ingesting 150,000 Uber ride records from a raw CSV into a queryable Snowflake warehouse, with a Streamlit analytics dashboard on top.

---

## Architecture

```
Kaggle CSV
    │
    ▼
Amazon S3  ──────────────────────  raw/uber_data.csv
    │
    │  boto3 (Python)
    ▼
Pandas  ──────────────────────────  clean, transform, derive columns
    │
    │  boto3
    ▼
Amazon S3  ──────────────────────  clean/uber_data_clean.csv
    │
    │  COPY INTO (bulk load)
    ▼
Snowflake  ───────────────────────  UBER_DATA_PIPELINE.UBER_DATA.UBER_TRIPS
    │                               150,000 rows · 25 columns
    │
    ▼
Streamlit Dashboard  ─────────────  aggregated metrics, charts, filters
    │
    ▼
LangChain Chatbot  ───────────────  plain-English → SQL → answer  [in progress]
```

---

## Tech Stack

| Layer | Tool | Role |
|---|---|---|
| Storage | Amazon S3 | Holds raw and clean CSV files |
| Processing | Python 3.11 · pandas | Cleaning, type casting, derived columns |
| AWS access | boto3 | Read/write S3 from Python |
| Warehouse | Snowflake | Cloud data warehouse, bulk loaded via `COPY INTO` |
| Snowflake connector | snowflake-connector-python | Python ↔ Snowflake |
| Dashboard | Streamlit · Plotly | Interactive analytics UI |
| Chatbot | LangChain · Claude API | Natural language querying over Snowflake |
| Config | python-dotenv | Credentials loaded from `.env`, never hardcoded |
| IDE | VS Code | |

---

## Dataset

- **Source:** Kaggle — Uber rides (NCR / Delhi, fares in ₹)
- **Size:** 150,000 rows, 21 raw columns → 25 after cleaning
- **Booking statuses:** Completed (93k) · Cancelled by Driver (27k) · No Driver Found (10.5k) · Cancelled by Customer (10.5k) · Incomplete (9k)

### Cleaning decisions

| Decision | Reason |
|---|---|
| Business nulls left as NULL | Cancellation reasons, incomplete reasons — only populated for specific statuses. Filling them would corrupt the data. |
| `Avg_VTAT` nulls filled with median | Genuine missing values, not status-dependent. |
| Exact-row duplicates dropped | Confirmed data artifacts. |
| 1,233 duplicate Booking IDs flagged | Kept in table as `Is_Duplicate_Booking = TRUE` for auditability. |
| Date and Time parsed to proper types | Source file stored both as plain strings. |
| `Hour_of_Day`, `Day_of_Week`, `Month` derived | Pre-computed for time-based analysis without repeated extraction at query time. |

---

## Project Structure

```
Uber_Data-Pipeline/
│
├── .env                      ← credentials (never committed)
├── .gitignore
├── requirements.txt
│
├── read_from_s3.py           ← reads raw CSV from S3 into pandas
├── clean_data.py             ← cleans data, pushes clean CSV back to S3
├── load_to_snowflake.py      ← bulk loads clean CSV into Snowflake
│
├── app.py                    ← Streamlit layout, filters, KPI scorecard
├── data.py                   ← Snowflake connection + cached query layer
├── charts.py                 ← Plotly figure builders
├── theme.py                  ← colours, formatting, CSS
│
├── dashboard_images/         ← README screenshots
│
└── .streamlit/
    └── config.toml           ← Streamlit theme config
```

---

## Dashboard

Connects directly to Snowflake. All aggregation runs in the warehouse — no raw rows are pulled into the app.

**Scorecard:** Revenue · Total bookings · Completion rate · Cancellation rate · Avg customer rating

**Revenue:** Monthly trend · By vehicle type · Top pickup locations

**Operations:** Booking outcomes by status · Demand by hour of day

**Detail (expander):** Cancellation reasons (driver vs. customer) · Payment mix · Ratings by vehicle type

![Dashboard overview with filters](dashboard_images/img1.1.png)

![Revenue and analytics](dashboard_images/img1.png)

![Operations view](dashboard_images/img2.png)

**To run:**
```
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\streamlit run app.py
```

Requires the same `.env` used by the pipeline scripts.

---

## S3 Bucket Layout

```
gaurav-uber-data-pipeline-bucket/
├── raw/uber_data.csv
├── clean/uber_data_clean.csv
└── analytics/               ← reserved
```

---

## Snowflake

| Property | Value |
|---|---|
| Database | `UBER_DATA_PIPELINE` |
| Schema | `UBER_DATA` |
| Table | `UBER_TRIPS` |
| Warehouse | `COMPUTE_WH` |
| Load method | `COPY INTO` from S3 stage |

---

## Next: LangChain Chatbot

`data.py` is the shared connection layer. The chatbot will use:

```
snowflake://<user>:<password>@<account>/UBER_DATA_PIPELINE/UBER_DATA?warehouse=COMPUTE_WH
```

`SQLDatabase.from_uri(...)` + a LangChain SQL agent → plain-English questions answered with live Snowflake queries.
