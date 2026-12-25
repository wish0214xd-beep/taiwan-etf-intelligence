-- Initial research schema.
-- Data-source ingestion is disabled until the relevant usage terms are reviewed.
-- PostgreSQL 15+.

CREATE TABLE IF NOT EXISTS data_sources (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    base_url TEXT,
    access_mode VARCHAR(20) NOT NULL DEFAULT 'manual'
        CHECK (access_mode IN ('public', 'delayed', 'licensed', 'manual')),
    usage_terms_reviewed BOOLEAN NOT NULL DEFAULT FALSE,
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS instruments (
    symbol VARCHAR(30) PRIMARY KEY,
    name_zh VARCHAR(200) NOT NULL,
    name_en VARCHAR(200),
    instrument_type VARCHAR(20) NOT NULL
        CHECK (instrument_type IN ('ETF', 'STOCK', 'INDEX', 'OTHER')),
    exchange_code VARCHAR(20) NOT NULL
        CHECK (exchange_code IN ('TWSE', 'TPEx', 'OTHER')),
    listing_date DATE,
    delisting_date DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    metadata JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS daily_quotes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    symbol VARCHAR(30) NOT NULL REFERENCES instruments(symbol),
    trade_date DATE NOT NULL,
    open_price NUMERIC(20, 6),
    high_price NUMERIC(20, 6),
    low_price NUMERIC(20, 6),
    close_price NUMERIC(20, 6),
    adjusted_close NUMERIC(20, 6),
    volume BIGINT,
    turnover NUMERIC(24, 4),
    source_id BIGINT NOT NULL REFERENCES data_sources(id),
    source_published_at TIMESTAMPTZ,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_record_hash VARCHAR(128) NOT NULL,
    quality_status VARCHAR(20) NOT NULL DEFAULT 'unverified'
        CHECK (quality_status IN ('unverified', 'valid', 'warning', 'rejected')),
    quality_notes TEXT,
    UNIQUE (symbol, trade_date, source_id, source_record_hash),
    CHECK (volume IS NULL OR volume >= 0),
    CHECK (high_price IS NULL OR low_price IS NULL OR high_price >= low_price)
);

CREATE INDEX IF NOT EXISTS idx_daily_quotes_symbol_date
    ON daily_quotes (symbol, trade_date DESC);

CREATE TABLE IF NOT EXISTS etf_holdings (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    etf_symbol VARCHAR(30) NOT NULL REFERENCES instruments(symbol),
    constituent_symbol VARCHAR(30) NOT NULL,
    report_date DATE NOT NULL,
    weight_pct NUMERIC(12, 8),
    units NUMERIC(24, 6),
    source_id BIGINT NOT NULL REFERENCES data_sources(id),
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_record_hash VARCHAR(128) NOT NULL,
    quality_status VARCHAR(20) NOT NULL DEFAULT 'unverified'
        CHECK (quality_status IN ('unverified', 'valid', 'warning', 'rejected')),
    UNIQUE (etf_symbol, constituent_symbol, report_date, source_id, source_record_hash),
    CHECK (weight_pct IS NULL OR (weight_pct >= 0 AND weight_pct <= 100))
);

CREATE INDEX IF NOT EXISTS idx_etf_holdings_report
    ON etf_holdings (etf_symbol, report_date DESC);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id BIGINT REFERENCES data_sources(id),
    dataset_name VARCHAR(120) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL DEFAULT 'running'
        CHECK (status IN ('running', 'succeeded', 'partial', 'failed')),
    records_seen INTEGER NOT NULL DEFAULT 0,
    records_inserted INTEGER NOT NULL DEFAULT 0,
    records_rejected INTEGER NOT NULL DEFAULT 0,
    error_summary TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::JSONB
);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_started
    ON ingestion_runs (started_at DESC);
