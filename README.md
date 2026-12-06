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
- [ ] Fase 0 — Setup
- [ ] Fase 1 — Ingestion → Bronze
- [ ] Fase 2 — dbt → Silver & Gold
- [ ] Fase 3 — Orchestration (Workflows)
- [ ] Fase 4 — Dashboard (Power BI)
- [ ] Fase 5 — Poles portofolio

## Cara Menjalankan
_(Diisi seiring progres tiap fase.)_

## Struktur
```
notebooks/   # notebook Databricks (ingestion)
dbt/         # project dbt (transformasi silver & gold)
workflows/   # definisi Databricks Job
dashboard/   # file Power BI + screenshot
```

## Desain
Lihat dokumen desain lengkap: `docs/finance-pipeline-design.md` (di repo induk).
