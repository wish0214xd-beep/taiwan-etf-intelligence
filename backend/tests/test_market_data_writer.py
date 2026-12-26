from datetime import date
import json
import os
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.market_data_writer import (
    DataIngestionError,
    save_market_record,
)


def make_record(**overrides):
    record = {
        "symbol": "0050",
        "trade_date": date(2026, 12, 25),
        "open_price": "60",
        "high_price": "61",
        "low_price": "59",
        "close_price": "60.5",
        "volume": 1000,
        "turnover": "60500",
        "source_record_hash": "test-authorization-gate",
        "raw_payload": {
            "Code": "0050",
            "OpeningPrice": "60",
            "HighestPrice": "61",
            "LowestPrice": "59",
            "ClosingPrice": "60.5",
        },
        "source_published_at": None,
        "quality_status": "valid",
        "quality_notes": None,
    }
    record.update(overrides)
    return record


def _authorized_results(*, raw_id=11, quote_id=12):
    source_result = MagicMock()
    source_result.mappings.return_value.first.return_value = {"id": 7}

    instrument_result = MagicMock()
    instrument_result.first.return_value = ("0050",)

    raw_result = MagicMock()
    raw_result.scalar_one_or_none.return_value = raw_id

    quote_result = MagicMock()
    quote_result.scalar_one_or_none.return_value = quote_id

    return source_result, instrument_result, raw_result, quote_result


def test_unauthorized_source_is_rejected():
    with patch(
        "app.market_data_writer.SessionLocal.begin"
    ) as mock_transaction:
        mock_transaction.return_value.__enter__.return_value.execute.return_value.mappings.return_value.first.return_value = None

        with pytest.raises(
            DataIngestionError,
            match="公開再散布授權檢查",
        ):
            save_market_record(make_record())


def test_rejected_quality_is_archived_without_creating_a_quote():
    with patch(
        "app.market_data_writer.SessionLocal.begin"
    ) as mock_transaction:
        db = mock_transaction.return_value.__enter__.return_value
        source_result, instrument_result, raw_result, _ = _authorized_results(
            raw_id=321
        )
        db.execute.side_effect = [
            source_result,
            instrument_result,
            raw_result,
        ]

        result = save_market_record(
            make_record(
                quality_status="rejected",
                quality_notes="OHLC relationship check failed.",
            )
        )

        raw_sql = str(db.execute.call_args_list[2].args[0])
        raw_params = db.execute.call_args_list[2].args[1]

    assert result == {
        "status": "rejected",
        "id": 321,
        "raw_record_id": 321,
        "symbol": "0050",
    }
    assert "INSERT INTO raw_market_records" in raw_sql
    assert json.loads(raw_params["raw_payload"])["Code"] == "0050"
    assert db.execute.call_count == 3


def test_missing_required_field_is_rejected():
    record = make_record()
    record["source_record_hash"] = None

    with pytest.raises(
        DataIngestionError,
        match="缺少必要欄位",
    ):
        save_market_record(record)


def test_missing_raw_payload_is_rejected():
    record = make_record()
    record["raw_payload"] = None

    with pytest.raises(
        DataIngestionError,
        match="缺少必要欄位",
    ):
        save_market_record(record)


def test_non_dictionary_record_is_rejected():
    with pytest.raises(DataIngestionError, match="格式錯誤"):
        save_market_record(None)


def test_empty_required_field_is_rejected():
    with pytest.raises(DataIngestionError, match="缺少必要欄位"):
        save_market_record(make_record(source_record_hash=""))


def test_extra_input_fields_are_not_passed_to_quote_insert():
    with patch(
        "app.market_data_writer.SessionLocal.begin"
    ) as mock_transaction:
        db = mock_transaction.return_value.__enter__.return_value
        source_result, instrument_result, raw_result, quote_result = _authorized_results()
        db.execute.side_effect = [
            source_result,
            instrument_result,
            raw_result,
            quote_result,
        ]

        result = save_market_record(
            make_record(untrusted_extra_field="must_not_reach_sql")
        )

        raw_parameters = db.execute.call_args_list[2].args[1]
        quote_parameters = db.execute.call_args_list[3].args[1]

    assert result == {
        "status": "inserted",
        "id": 12,
        "raw_record_id": 11,
        "symbol": "0050",
    }
    assert "untrusted_extra_field" not in raw_parameters
    assert "untrusted_extra_field" not in quote_parameters
    assert quote_parameters["source_id"] == 7
    assert "raw_payload" not in quote_parameters


def test_postgres_writer_archives_raw_rows_and_only_publishes_accepted_quotes(
    monkeypatch,
):
    """Exercise the raw archive and quote writer against real PostgreSQL."""
    if os.getenv("RUN_POSTGRES_INTEGRATION_TESTS") != "1":
        pytest.skip("PostgreSQL integration test is enabled in CI only.")

    database_url = os.getenv("DATABASE_URL", "")
    if not database_url.startswith("postgresql"):
        pytest.fail("PostgreSQL integration test requires a PostgreSQL DATABASE_URL.")

    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                connection.execute(
                    text(
                        """
                        CREATE TEMPORARY TABLE data_sources (
                            id BIGINT PRIMARY KEY,
                            code VARCHAR(80) NOT NULL,
                            enabled BOOLEAN NOT NULL,
                            usage_terms_reviewed BOOLEAN NOT NULL,
                            public_redistribution_approved BOOLEAN NOT NULL,
                            authorization_confirmed_at TIMESTAMPTZ
                        )
                        """
                    )
                )
                connection.execute(
                    text(
                        """
                        CREATE TEMPORARY TABLE instruments (
                            symbol VARCHAR(30) PRIMARY KEY,
                            is_active BOOLEAN NOT NULL
                        )
                        """
                    )
                )
                connection.execute(
                    text(
                        """
                        CREATE TEMPORARY TABLE raw_market_records (
                            id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                            ingestion_run_id BIGINT,
                            source_id BIGINT NOT NULL,
                            dataset_name VARCHAR(120) NOT NULL,
                            symbol VARCHAR(30),
                            source_trade_date DATE,
                            source_published_at TIMESTAMPTZ,
                            source_record_hash VARCHAR(128) NOT NULL,
                            raw_payload JSONB NOT NULL,
                            quality_status VARCHAR(20) NOT NULL,
                            quality_notes TEXT,
                            UNIQUE (source_id, dataset_name, source_record_hash)
                        )
                        """
                    )
                )
                connection.execute(
                    text(
                        """
                        CREATE TEMPORARY TABLE daily_quotes (
                            id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                            symbol VARCHAR(30) NOT NULL,
                            trade_date DATE NOT NULL,
                            open_price NUMERIC(20, 6),
                            high_price NUMERIC(20, 6),
                            low_price NUMERIC(20, 6),
                            close_price NUMERIC(20, 6),
                            volume BIGINT,
                            turnover NUMERIC(24, 4),
                            source_id BIGINT NOT NULL,
                            source_published_at TIMESTAMPTZ,
                            source_record_hash VARCHAR(128) NOT NULL,
                            quality_status VARCHAR(20) NOT NULL,
                            quality_notes TEXT,
                            UNIQUE (symbol, trade_date, source_id, source_record_hash)
                        )
                        """
                    )
                )
                connection.execute(
                    text(
                        """
                        INSERT INTO data_sources (
                            id, code, enabled, usage_terms_reviewed,
                            public_redistribution_approved, authorization_confirmed_at
                        )
                        VALUES (
                            1, 'PG_TEST_SOURCE', TRUE, TRUE, TRUE,
                            '2026-12-25T00:00:00+00:00'
                        )
                        """
                    )
                )
                connection.execute(
                    text(
                        """
                        INSERT INTO instruments (symbol, is_active)
                        VALUES ('0050', TRUE)
                        """
                    )
                )

                test_session_local = sessionmaker(
                    bind=connection,
                    autoflush=False,
                    autocommit=False,
                    expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                )
                monkeypatch.setattr(
                    "app.market_data_writer.SessionLocal",
                    test_session_local,
                )

                valid_record = make_record(source_record_hash="pg-valid-hash")
                rejected_record = make_record(
                    source_record_hash="pg-rejected-hash",
                    quality_status="rejected",
                    quality_notes="OHLC relationship check failed.",
                )

                inserted = save_market_record(
                    valid_record,
                    source_code="PG_TEST_SOURCE",
                )
                rejected = save_market_record(
                    rejected_record,
                    source_code="PG_TEST_SOURCE",
                )
                duplicate = save_market_record(
                    valid_record,
                    source_code="PG_TEST_SOURCE",
                )

                raw_rows = connection.execute(
                    text(
                        """
                        SELECT quality_status, raw_payload ->> 'Code' AS source_code
                        FROM raw_market_records
                        ORDER BY source_record_hash
                        """
                    )
                ).mappings().all()
                quote_count = connection.execute(
                    text("SELECT COUNT(*) FROM daily_quotes")
                ).scalar_one()

                assert inserted["status"] == "inserted"
                assert inserted["raw_record_id"] is not None
                assert rejected["status"] == "rejected"
                assert rejected["raw_record_id"] is not None
                assert duplicate["status"] == "duplicate"
                assert len(raw_rows) == 2
                assert all(row["source_code"] == "0050" for row in raw_rows)
                assert {row["quality_status"] for row in raw_rows} == {
                    "valid",
                    "rejected",
                }
                assert quote_count == 1
            finally:
                transaction.rollback()
    finally:
        engine.dispose()
