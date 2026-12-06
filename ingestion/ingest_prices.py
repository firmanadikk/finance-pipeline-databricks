"""
Ingest harga pasar harian (yfinance) -> tabel Delta `finance.bronze.prices_raw`
di Databricks, lewat SQL warehouse.

Dijalankan DI LAPTOP (bukan di dalam Databricks), karena serverless Free Edition
tidak boleh akses internet bebas. Pola: extract di luar -> load ke lake.

Idempotent: delete-insert per (ticker, date), jadi jalan berkali-kali tidak dobel.

Prasyarat:
  pip install -r ingestion/requirements.txt
  file .env sudah diisi (DATABRICKS_HOST, DATABRICKS_HTTP_PATH, DATABRICKS_TOKEN)
Jalankan dari root proyek:
  python ingestion/ingest_prices.py
"""

import os
from datetime import datetime, timedelta, timezone

import pandas as pd
import yfinance as yf
from databricks import sql
from dotenv import load_dotenv

# --- Konfigurasi -----------------------------------------------------------
load_dotenv()

HOST = os.environ["DATABRICKS_HOST"]
HTTP_PATH = os.environ["DATABRICKS_HTTP_PATH"]
TOKEN = os.environ["DATABRICKS_TOKEN"]
CATALOG = os.getenv("DATABRICKS_CATALOG", "finance")
SCHEMA = "bronze"
TABLE = "prices_raw"
FQN = f"{CATALOG}.{SCHEMA}.{TABLE}"

TICKERS = ["AAPL", "MSFT", "GOOGL", "BBCA.JK", "BTC-USD", "ETH-USD"]
LOOKBACK_DAYS = 30


# --- 1. Tarik data dari yfinance ------------------------------------------
def fetch_prices() -> pd.DataFrame:
    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=LOOKBACK_DAYS)

    frames = []
    for t in TICKERS:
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
            # Nama kolom tanggal biasanya "Date" (data harian).
            date_col = "Date" if "Date" in raw.columns else raw.columns[0]
            # Ambil tanggal LOKAL lalu buang timezone. Tiap ticker homogen tz-nya,
            # jadi tidak kena error "tz-aware" saat frame digabung.
            raw["date"] = raw[date_col].dt.date
            raw["ticker"] = t
            frames.append(
                raw[["ticker", "date", "Open", "High", "Low", "Close", "Volume"]]
            )
            print(f"[ok]   {t}: {len(raw)} baris")
        except Exception as e:
            print(f"[fail] {t}: {e}")

    if not frames:
        raise SystemExit("Tidak ada data sama sekali dari semua ticker.")

    out = pd.concat(frames, ignore_index=True).rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume",
        }
    )
    out = out.dropna(subset=["close"])
    out["ingested_at"] = datetime.now(timezone.utc)
    print(f"Total baris siap di-load: {len(out)}")
    return out


# --- 2. Load ke Databricks (idempotent) -----------------------------------
def load_to_bronze(df: pd.DataFrame) -> None:
    rows = [
        (
            r.ticker,
            r.date,  # python date -> DATE
            float(r.open),
            float(r.high),
            float(r.low),
            float(r.close),
            int(r.volume),
            r.ingested_at.to_pydatetime(),  # -> TIMESTAMP
        )
        for r in df.itertuples(index=False)
    ]
    keys = [(r[0], r[1]) for r in rows]  # (ticker, date)

    with sql.connect(
        server_hostname=HOST, http_path=HTTP_PATH, access_token=TOKEN
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {FQN} (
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

            # Idempotency: buang baris lama untuk (ticker, date) yang akan dimuat,
            # lalu insert baru. Aman walau sebagian ticker gagal (hanya key yang
            # benar-benar diambil yang dihapus).
            cur.executemany(
                f"DELETE FROM {FQN} WHERE ticker = ? AND date = ?", keys
            )
            cur.executemany(
                f"""
                INSERT INTO {FQN}
                    (ticker, date, open, high, low, close, volume, ingested_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

            # Verifikasi
            cur.execute(f"SELECT count(*) FROM {FQN}")
            total = cur.fetchone()[0]
            print(f"Total baris di {FQN}: {total}")

            cur.execute(
                f"SELECT ticker, count(*) c, min(date) a, max(date) b "
                f"FROM {FQN} GROUP BY ticker ORDER BY ticker"
            )
            print("Per ticker (ticker, rows, first_date, last_date):")
            for row in cur.fetchall():
                print("  ", tuple(row))

            cur.execute(
                f"SELECT count(*) FROM (SELECT ticker, date FROM {FQN} "
                f"GROUP BY ticker, date HAVING count(*) > 1)"
            )
            dups = cur.fetchone()[0]
            print(f"Duplikat (harus 0): {dups}")


if __name__ == "__main__":
    df = fetch_prices()
    load_to_bronze(df)
    print("Selesai.")
