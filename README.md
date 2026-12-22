# Finance Data Pipeline on Databricks

[![daily-pipeline](https://github.com/firmanadikk/finance-pipeline-databricks/actions/workflows/daily_pipeline.yml/badge.svg)](https://github.com/firmanadikk/finance-pipeline-databricks/actions/workflows/daily_pipeline.yml)

Every morning at 06:00 WIB this pipeline pulls daily prices for six instruments (Apple, Microsoft, Alphabet, Bank Central Asia, Bitcoin and Ethereum), loads them into Databricks and rebuilds a small star schema with daily returns and 7- and 30-day moving averages. I built it to learn data engineering end to end on the Databricks Free Edition.

## How it works

```mermaid
flowchart LR
    A[yfinance API] --> B[Python ingestion<br/>GitHub Actions runner]
    B -->|SQL warehouse| C[(bronze<br/>prices_raw)]
    C -->|dbt| D[(silver<br/>stg_prices)]
    D -->|dbt| E[(gold<br/>dim_ticker<br/>fct_daily_prices)]
    E -.-> F[Power BI dashboard<br/>planned]
```

1. **Ingestion** (`ingestion/ingest_prices.py`) fetches the last 30 days from yfinance and writes them to `finance.bronze.prices_raw` through the Databricks SQL connector. It deletes and re-inserts each (ticker, date) pair, so running it twice doesn't create duplicates.
2. **Silver** (`dbt/models/silver/stg_prices.sql`) casts types, drops rows with no closing price and keeps only the latest version of each (ticker, date).
3. **Gold** (`dbt/models/gold/`) builds `dim_ticker` (name and asset type per instrument) and `fct_daily_prices` (price change, daily return, MA-7 and MA-30).
4. **Tests:** 13 dbt data quality tests, covering not-null and unique keys, the relationship between fact and dimension, and a custom check that no closing price is negative.
5. **Orchestration** (`.github/workflows/daily_pipeline.yml`) starts the SQL warehouse, runs ingestion, then `dbt run` and `dbt test`. It also has a manual "Run workflow" button.

Why does ingestion run outside Databricks? Serverless compute on the Free Edition has no open internet access, so it can't call yfinance. The pattern here is extract outside, load into the lakehouse.

## Tech stack

Python · Databricks (Unity Catalog, Delta Lake, serverless SQL warehouse) · dbt (`dbt-databricks`) · GitHub Actions · Power BI (planned)

## Progress

- [x] Setup
- [x] Ingestion to bronze
- [x] dbt silver and gold models with tests
- [x] Daily orchestration on GitHub Actions
- [ ] Power BI dashboard
- [ ] Portfolio polish

## Run it yourself

You need a Databricks workspace (the Free Edition works) and a SQL warehouse.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r ingestion/requirements.txt -r dbt/requirements.txt

Copy-Item .env.example .env   # then fill in host, HTTP path and token

python ingestion/start_warehouse.py
python ingestion/ingest_prices.py

cd dbt
dotenv -f ../.env run -- dbt run  --profiles-dir .
dotenv -f ../.env run -- dbt test --profiles-dir .
```

To run it on a schedule from your fork, add three repository secrets under Settings → Secrets and variables → Actions: `DATABRICKS_HOST`, `DATABRICKS_HTTP_PATH` and `DATABRICKS_TOKEN`.

## Project structure

```
.github/workflows/   daily GitHub Actions pipeline
ingestion/           warehouse start-up + yfinance -> bronze loader
dbt/                 silver and gold models, tests, profile
dashboard/           Power BI file and screenshots (in progress)
```

## Known limitation

A Free Edition workspace gets marked INACTIVE when nobody logs in to the UI for a while, and API calls from CI don't count as activity. When that happens Databricks refuses to start the warehouse (`denyReason: INACTIVE`) and the workflow fails with a message explaining why. The fix is to log in, start the warehouse once, and re-run the workflow. Paid workspaces don't have this restriction.
