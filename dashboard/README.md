# Dashboard (Power BI)

Power BI Desktop membaca tabel `gold` dari Databricks lewat SQL warehouse,
lalu menampilkan harga, moving average, volume, dan daily return per ticker.

## 0. Nyalakan warehouse
Login ke Databricks → **SQL Warehouses** → **Start**. Tunggu status **Running**.
(Konektor tidak bisa connect kalau warehouse mati / workspace INACTIVE.)

## 1. Koneksi
1. Power BI Desktop → **Home → Get data → More… → Databricks** (bukan *Azure Databricks*).
2. Isi:
   - **Server Hostname**: dari warehouse → Connection details (tanpa `https://`)
   - **HTTP Path**: `/sql/1.0/warehouses/...`
   - **Data Connectivity mode**: **Import**
3. Autentikasi: tab **Personal Access Token** → tempel token.
4. Navigator → **finance → gold** → centang `dim_ticker` dan `fct_daily_prices` → **Load**.

## 2. Relasi
Model view → pastikan ada relasi `dim_ticker[ticker] 1—* fct_daily_prices[ticker]`.
Kalau belum ada, tarik `ticker` dari satu tabel ke tabel lainnya.

## 3. Measures (Home → New measure)
```dax
Last Close =
VAR d = MAX(fct_daily_prices[price_date])
RETURN CALCULATE(MAX(fct_daily_prices[close]), fct_daily_prices[price_date] = d)
```
```dax
Last Daily Return =
VAR d = MAX(fct_daily_prices[price_date])
RETURN CALCULATE(MAX(fct_daily_prices[daily_return]), fct_daily_prices[price_date] = d)
```
Untuk `Last Daily Return`, klik tombol **%** di tab *Measure tools*.

## 4. Visual
| Visual | Isian |
|---|---|
| Slicer | `dim_ticker[name]` — Format → Slicer settings → **Single select** ON |
| Line chart | X: `price_date` (bukan Date Hierarchy) · Y: `close`, `ma_7`, `ma_30` |
| Column chart | X: `price_date` · Y: `volume` |
| Card ×2 | `Last Close`, `Last Daily Return` |

> Single select wajib: harga BBCA dalam rupiah, ticker lain dalam dolar — skala
> harga tidak boleh dicampur dalam satu chart.

## 5. Simpan
**File → Save as** `finance.pbix` di folder ini. Simpan juga screenshot ke
`dashboard/screenshots/` untuk README utama & portofolio.
