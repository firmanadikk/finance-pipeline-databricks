# Databricks notebook source
# MAGIC %md
# MAGIC # 01 — Ingest Bronze
# MAGIC Tarik harga pasar harian via `yfinance`, simpan ke tabel Delta
# MAGIC `finance.bronze.prices_raw` dengan pola **MERGE** (idempotent).
# MAGIC
# MAGIC - Jalan 2x untuk tanggal sama → tidak dobel.
# MAGIC - Ticker gagal / data kosong (hari libur) → di-skip, notebook tidak gagal total.

# COMMAND ----------

# MAGIC %md ### 1. Install library (serverless tidak punya yfinance bawaan)

# COMMAND ----------

# MAGIC %pip install yfinance
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md ### 2. Parameter
# MAGIC Bisa diubah lewat widget di atas notebook, atau diisi saat jadi Job (Fase 3).

# COMMAND ----------

dbutils.widgets.text("catalog", "finance")
dbutils.widgets.text("schema", "bronze")
dbutils.widgets.text("table", "prices_raw")
dbutils.widgets.text("lookback_days", "30")
dbutils.widgets.text(
    "tickers", "AAPL,MSFT,GOOGL,BBCA.JK,BTC-USD,ETH-USD"
)

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
table = dbutils.widgets.get("table")
lookback_days = int(dbutils.widgets.get("lookback_days"))
tickers = [t.strip() for t in dbutils.widgets.get("tickers").split(",") if t.strip()]

full_table = f"{catalog}.{schema}.{table}"
print(f"Target  : {full_table}")
print(f"Tickers : {tickers}")
print(f"Lookback: {lookback_days} hari")

# COMMAND ----------

# MAGIC %md ### 3. Tarik data dari yfinance
# MAGIC Loop per ticker supaya satu ticker yang gagal tidak menjatuhkan yang lain.

# COMMAND ----------

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta, timezone

end_date = datetime.now(timezone.utc).date()
start_date = end_date - timedelta(days=lookback_days)

frames = []
for t in tickers:
    try:
        raw = yf.Ticker(t).history(
            start=start_date.isoformat(),
            end=(end_date + timedelta(days=1)).isoformat(),
            auto_adjust=False,
        )
        if raw is None or raw.empty:
            print(f"[skip] {t}: tidak ada data pada rentang ini")
            continue
        raw = raw.reset_index()
        raw["ticker"] = t
        frames.append(raw)
        print(f"[ok]   {t}: {len(raw)} baris")
    except Exception as e:
        print(f"[fail] {t}: {e}")

if not frames:
    raise Exception("Tidak ada data sama sekali dari semua ticker — hentikan.")

# COMMAND ----------

# MAGIC %md ### 4. Rapikan ke bentuk kolom bronze

# COMMAND ----------

pdf = pd.concat(frames, ignore_index=True)

# "Date" muncul setelah reset_index() untuk data harian
pdf["date"] = pd.to_datetime(pdf["Date"]).dt.date

out = pdf[["ticker", "date", "Open", "High", "Low", "Close", "Volume"]].rename(
    columns={
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
    }
)
out["ingested_at"] = datetime.now(timezone.utc)

# buang baris tanpa harga close (jaga-jaga)
out = out.dropna(subset=["close"])
print(f"Total baris siap di-load: {len(out)}")
display(out.head(10))

# COMMAND ----------

# MAGIC %md ### 5. Ke Spark + paksa tipe data yang benar

# COMMAND ----------

from pyspark.sql import functions as F

sdf = (
    spark.createDataFrame(out)
    .withColumn("ticker", F.col("ticker").cast("string"))
    .withColumn("date", F.col("date").cast("date"))
    .withColumn("open", F.col("open").cast("double"))
    .withColumn("high", F.col("high").cast("double"))
    .withColumn("low", F.col("low").cast("double"))
    .withColumn("close", F.col("close").cast("double"))
    .withColumn("volume", F.col("volume").cast("bigint"))
    .withColumn("ingested_at", F.col("ingested_at").cast("timestamp"))
)
sdf.printSchema()

# COMMAND ----------

# MAGIC %md ### 6. Buat tabel bronze (sekali) + MERGE (idempotent)

# COMMAND ----------

spark.sql(
    f"""
    CREATE TABLE IF NOT EXISTS {full_table} (
        ticker      STRING,
        date        DATE,
        open        DOUBLE,
        high        DOUBLE,
        low         DOUBLE,
        close       DOUBLE,
        volume      BIGINT,
        ingested_at TIMESTAMP
    ) USING DELTA
    """
)

sdf.createOrReplaceTempView("updates")

spark.sql(
    f"""
    MERGE INTO {full_table} AS target
    USING updates AS source
      ON target.ticker = source.ticker AND target.date = source.date
    WHEN MATCHED THEN UPDATE SET *
    WHEN NOT MATCHED THEN INSERT *
    """
)
print("MERGE selesai.")

# COMMAND ----------

# MAGIC %md ### 7. Verifikasi

# COMMAND ----------

print("Jumlah baris total:")
display(spark.sql(f"SELECT count(*) AS total_rows FROM {full_table}"))

print("Jumlah baris per ticker:")
display(
    spark.sql(
        f"SELECT ticker, count(*) AS rows, min(date) AS first_date, max(date) AS last_date "
        f"FROM {full_table} GROUP BY ticker ORDER BY ticker"
    )
)

print("Cek duplikat (seharusnya kosong):")
display(
    spark.sql(
        f"SELECT ticker, date, count(*) AS c FROM {full_table} "
        f"GROUP BY ticker, date HAVING count(*) > 1"
    )
)
