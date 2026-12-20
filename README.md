# Finance Data Pipeline (Databricks)

Pipeline data **end-to-end** untuk harga pasar saham/crypto harian, dibangun di
atas **Databricks Free Edition**. Proyek portofolio Data Engineering.

## Arsitektur

```
 yfinance ──► notebook Python ──► Delta Lake (Unity Catalog)
                                   ├─ bronze : harga mentah
                                   ├─ silver : dibersihkan
                                   └─ gold   : star schema + metrik
                                        │  (transformasi via dbt)
                                        ▼
            Databricks Workflows ── jadwalkan harian
                                        │
                                        ▼
                                   Power BI ── dashboard
```

## Tech Stack
- **Databricks Free Edition** — serverless, Unity Catalog, SQL warehouse
- **PySpark + Delta Lake** — ingestion & storage (arsitektur Medallion)
- **dbt** (`dbt-databricks`) — transformasi silver → gold + data quality test
- **Databricks Workflows** — orchestration & scheduling
- **Power BI Desktop** — dashboard
- **GitHub** — version control

## Status Pembangunan
- [x] Fase 0 — Setup
- [x] Fase 1 — Ingestion → Bronze
- [x] Fase 2 — dbt → Silver & Gold
- [ ] Fase 3 — Orchestration (GitHub Actions)
- [ ] Fase 4 — Dashboard (Power BI)
- [ ] Fase 5 — Poles portofolio

> Catatan: ingestion dijalankan **di luar Databricks** (laptop/CI) karena
> serverless Free Edition tidak punya akses internet bebas; data di-load ke
> tabel Delta lewat SQL warehouse.

## Cara Menjalankan

### Fase 1 — Ingestion (jalan di laptop)
```powershell
# dari root proyek
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r ingestion/requirements.txt

# salin .env.example -> .env lalu isi host, http path, token Databricks
Copy-Item .env.example .env

python ingestion/ingest_prices.py
```
Hasil: tabel `finance.bronze.prices_raw` terisi (idempotent, aman dijalankan ulang).

### Fase 2 — Transformasi dbt (jalan di laptop)
```powershell
pip install -r dbt/requirements.txt
cd dbt
dotenv -f ../.env run -- dbt debug --profiles-dir .   # tes koneksi
dotenv -f ../.env run -- dbt run   --profiles-dir .   # bangun silver & gold
dotenv -f ../.env run -- dbt test  --profiles-dir .   # data quality
```
Hasil: `finance.silver.stg_prices`, `finance.gold.dim_ticker`, `finance.gold.fct_daily_prices`
(dengan moving average & return harian), plus 13 data quality test.

### Fase 3 — Otomatis harian (GitHub Actions)
Workflow `.github/workflows/daily_pipeline.yml` menjalankan ingest → `dbt run` → `dbt test`
tiap hari pukul 06:00 WIB (23:00 UTC), plus bisa dijalankan manual lewat tab **Actions → Run workflow**.

Butuh 3 repository secrets (Settings → Secrets and variables → Actions):
`DATABRICKS_HOST`, `DATABRICKS_HTTP_PATH`, `DATABRICKS_TOKEN`.

Langkah pertama workflow (`ingestion/start_warehouse.py`) menyalakan SQL warehouse lewat API
Databricks dan menunggu status RUNNING, karena warehouse serverless otomatis mati saat idle.

> **Known limitation (Free Edition):** workspace ditandai **INACTIVE** kalau tidak ada login
> manusia ke UI selama beberapa waktu; panggilan API dari CI tidak dihitung sebagai aktivitas.
> Saat itu Databricks menolak menyalakan warehouse (`denyReason: INACTIVE`) dan workflow gagal
> dengan pesan yang menjelaskan hal ini. Perbaikan: login ke UI, Start warehouse / jalankan query,
> lalu jalankan ulang workflow. Di workspace Databricks berbayar batasan ini tidak ada.

_(Fase berikutnya diisi seiring progres.)_

## Struktur
```
notebooks/   # notebook Databricks (ingestion)
dbt/         # project dbt (transformasi silver & gold)
workflows/   # definisi Databricks Job
dashboard/   # file Power BI + screenshot
```

## Desain
Lihat dokumen desain lengkap: `docs/finance-pipeline-design.md` (di repo induk).
