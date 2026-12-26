# 系統架構（Phase 1 基礎）

## 高階架構

```text
Browser (React + TypeScript)
        |
        | HTTPS / JSON
        v
FastAPI application
        |
        +---- PostgreSQL (normalized metadata, raw-source archive and research records)
        |
        +---- Parquet files (historical and ML datasets; later phase)
        |
        +---- Data ingestion jobs (only approved sources; later phase)
        |
        +---- ML training / inference (local-first; later phase)
```

## Repository layout

- `src/`: React application and browser API client.
- `backend/app/`: FastAPI application.
- `backend/tests/`: backend tests.
- `database/migrations/`: initial PostgreSQL schema.
- `docs/`: product, architecture, data governance and acceptance documentation.
- `.github/workflows/`: continuous integration.

## Current API

- `GET /`: service information.
- `GET /api/v1/health`: process health only.

The health endpoint does not claim that PostgreSQL or market data is connected.

## Database domains

- `data_sources`: source identity, access mode, terms review and enablement.
- `instruments`: ETF, stock and index master list.
- `raw_market_records`: immutable-by-application source payload archive, source hash, dataset, fetch time, trade date and quality result.
- `daily_quotes`: source-attributed normalized daily market observations, with revision hashes.
- `etf_holdings`: dated historical holding weights.
- `ingestion_runs`: ingestion status, counts and error summary.

## Environment separation

Secrets and local credentials belong in an untracked `.env` file or deployment secret store. Never expose server credentials through `VITE_*` variables.

## Scale-up path

Start with one PostgreSQL service and local model training. Add a dedicated cache, background queue, object storage, time-series partitioning and GPU resources only after measured need.
