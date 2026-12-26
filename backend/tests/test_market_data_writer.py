from datetime import date
from unittest.mock import MagicMock, patch
import json

import pytest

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
