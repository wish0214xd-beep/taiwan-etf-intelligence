from datetime import date
from decimal import Decimal

import pytest

from app.market_data import normalize_twse_daily_record, parse_trade_date


def test_parse_roc_and_gregorian_dates() -> None:
    assert parse_trade_date("115/12/26") == date(2026, 12, 26)
    assert parse_trade_date("20261226") == date(2026, 12, 26)
    assert parse_trade_date("2026-12-26") == date(2026, 12, 26)


def test_normalize_0050_snapshot_row() -> None:
    row = normalize_twse_daily_record(
        {
            "Code": "0050",
            "Name": "元大台灣50",
            "OpeningPrice": "60.00",
            "HighestPrice": "61.50",
            "LowestPrice": "59.80",
            "ClosingPrice": "61.00",
            "TradeVolume": "1,234,000",
            "TradeValue": "74,000,000",
        },
        trade_date=date(2026, 12, 25),
    )

    assert row is not None
    assert row["symbol"] == "0050"
    assert row["trade_date"] == date(2026, 12, 25)
    assert row["open_price"] == Decimal("60.00")
    assert row["close_price"] == Decimal("61.00")
    assert row["volume"] == 1_234_000
    assert row["quality_status"] == "valid"
    assert len(row["source_record_hash"]) == 64
    assert row["raw_payload"]["Code"] == "0050"


def test_ignore_other_symbols() -> None:
    assert normalize_twse_daily_record({"Code": "2330"}, trade_date=date(2026, 12, 25)) is None


def test_missing_trade_date_fails_closed() -> None:
    with pytest.raises(ValueError, match="verified trade date"):
        normalize_twse_daily_record(
            {
                "Code": "0050",
                "OpeningPrice": "60",
                "HighestPrice": "61",
                "LowestPrice": "59",
                "ClosingPrice": "60",
            }
        )


def test_invalid_ohlc_is_rejected() -> None:
    row = normalize_twse_daily_record(
        {
            "Code": "0050",
            "OpeningPrice": "60",
            "HighestPrice": "58",
            "LowestPrice": "59",
            "ClosingPrice": "60",
            "TradeVolume": "100",
        },
        trade_date=date(2026, 12, 25),
    )
    assert row is not None
    assert row["quality_status"] == "rejected"


def test_roc_date_without_slashes() -> None:
    assert parse_trade_date("1151226") == date(2026, 12, 26)



def test_negative_values_are_rejected_even_when_ohlc_is_incomplete() -> None:
    row = normalize_twse_daily_record(
        {
            "Code": "0050",
            "OpeningPrice": "-1",
            "TradeVolume": "-100",
        },
        trade_date=date(2026, 12, 25),
    )

    assert row is not None
    assert row["quality_status"] == "rejected"
    assert "open_price" in row["quality_notes"]
    assert "volume" in row["quality_notes"]


def test_non_finite_numeric_values_are_rejected() -> None:
    with pytest.raises(ValueError, match="Non-finite numeric value"):
        normalize_twse_daily_record(
            {
                "Code": "0050",
                "OpeningPrice": "NaN",
                "HighestPrice": "61",
                "LowestPrice": "59",
                "ClosingPrice": "60",
            },
            trade_date=date(2026, 12, 25),
        )
