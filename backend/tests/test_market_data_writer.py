from datetime import date
from unittest.mock import MagicMock, patch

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
        "quality_status": "valid",
        "quality_notes": None,
    }
    record.update(overrides)
    return record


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


def test_rejected_quality_is_not_written():
    with pytest.raises(
        DataIngestionError,
        match="資料品質不合格",
    ):
        save_market_record(
            make_record(quality_status="rejected")
        )


def test_missing_required_field_is_rejected():
    record = make_record()
    record["source_record_hash"] = None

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


def test_extra_input_fields_are_not_passed_to_insert():
    with patch(
        "app.market_data_writer.SessionLocal.begin"
    ) as mock_transaction:
        db = mock_transaction.return_value.__enter__.return_value

        source_result = MagicMock()
        source_result.mappings.return_value.first.return_value = {"id": 7}
        instrument_result = MagicMock()
        instrument_result.first.return_value = ("0050",)
        insert_result = MagicMock()
        insert_result.scalar_one_or_none.return_value = 123

        db.execute.side_effect = [
            source_result,
            instrument_result,
            insert_result,
        ]

        result = save_market_record(
            make_record(untrusted_extra_field="must_not_reach_sql")
        )

        insert_parameters = db.execute.call_args_list[2].args[1]

    assert result == {
        "status": "inserted",
        "id": 123,
        "symbol": "0050",
    }
    assert "untrusted_extra_field" not in insert_parameters
    assert insert_parameters["source_id"] == 7
