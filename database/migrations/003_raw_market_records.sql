-- Immutable-by-application archive of source observations before normalized quote publication.
-- This table retains rejected observations for audit and quality-rule review.
-- Source collection remains disabled until the source passes written redistribution authorization.

CREATE TABLE IF NOT EXISTS raw_market_records (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ingestion_run_id BIGINT REFERENCES ingestion_runs(id) ON DELETE RESTRICT,
    source_id BIGINT NOT NULL REFERENCES data_sources(id) ON DELETE RESTRICT,
    dataset_name VARCHAR(120) NOT NULL,
    symbol VARCHAR(30),
    source_trade_date DATE,
    source_published_at TIMESTAMPTZ,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_record_hash VARCHAR(128) NOT NULL,
    raw_payload JSONB NOT NULL,
    quality_status VARCHAR(20) NOT NULL DEFAULT 'unverified'
        CHECK (quality_status IN ('unverified', 'valid', 'warning', 'rejected')),
    quality_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_id, dataset_name, source_record_hash)
);

CREATE INDEX IF NOT EXISTS idx_raw_market_records_symbol_date
    ON raw_market_records (symbol, source_trade_date DESC);

CREATE INDEX IF NOT EXISTS idx_raw_market_records_ingestion_run
    ON raw_market_records (ingestion_run_id);

COMMENT ON TABLE raw_market_records
IS 'Archived source observations, including rejected rows, retained for provenance and quality review.';

COMMENT ON COLUMN raw_market_records.raw_payload
IS 'Source JSON object as received; do not replace with normalized fields.';

COMMENT ON COLUMN raw_market_records.source_record_hash
IS 'SHA-256 hash of the canonicalized source record used for deduplication and provenance.';
