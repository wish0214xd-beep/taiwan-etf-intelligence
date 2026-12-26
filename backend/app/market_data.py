"""Pure normalization helpers for Taiwan Stock Exchange daily quote snapshots.

This module deliberately does not fetch data or write to the database. Source terms,
the presence of a verified trade date, and public redistribution permission must be
checked by the ingestion workflow before any records are published.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
import hashlib
import json
from typing import Any


def parse_trade_date(value: Any) -> date:
    """Parse ISO, Gregorian YYYYMMDD, or ROC YYY/MM/DD / YYYMMDD dates."""
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("A source-provided trade date is required.")

    if len(raw) == 10 and raw[4] == "-" and raw[7] == "-":
        try:
            return date.fromisoformat(raw)
        except ValueError as exc:
            raise ValueError(f"Invalid ISO trade date: {raw}") from exc

    digits = raw.replace("/", "").replace("-", "")
    if not digits.isdigit():
        raise ValueError(f"Unsupported trade date format: {raw}")

    if len(digits) == 8:
        year = int(digits[:4])
        month = int(digits[4:6])
        day = int(digits[6:8])
        if year >= 1911:
            return date(year, month, day)
        return date(year + 1911, month, day)

    if len(digits) == 7:
        return date(int(digits[:3]) + 1911, int(digits[3:5]), int(digits[5:7]))

    raise ValueError(f"Unsupported trade date format: {raw}")


def _first(record: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in record and record[key] not in (None, ""):
            return record[key]
    return None


def _decimal(value: Any, field_name: str) -> Decimal | None:
    if value is None:
        return None
    raw = str(value).strip().replace(",", "")
    if raw in ("", "--", "---", "N/A", "除權息", "X"):
        return None
    try:
        parsed = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric value for {field_name}: {value}") from exc

    if not parsed.is_finite():
        raise ValueError(f"Non-finite numeric value for {field_name}: {value}")

    return parsed


def normalize_twse_daily_record(
    record: dict[str, Any],
    *,
    trade_date: date | None = None,
    expected_symbol: str = "0050",
) -> dict[str, Any] | None:
    """Normalize one TWSE daily snapshot row; return None for other symbols.

    The endpoint is a latest-day snapshot. It may not include a trade-date field,
    so callers must supply a date verified from an authoritative market calendar
    or another source response. The function never substitutes today's date.
    """
    symbol = str(_first(record, "Code", "證券代號", "股票代號", "Symbol") or "").strip()
    if symbol != expected_symbol:
        return None

    raw_date = _first(record, "Date", "TradeDate", "trade_date", "資料日期", "交易日期")
    resolved_date = parse_trade_date(raw_date) if raw_date is not None else trade_date
    if resolved_date is None:
        raise ValueError("No verified trade date in record or caller context.")

    name = str(_first(record, "Name", "證券名稱", "股票名稱") or "").strip() or None
    open_price = _decimal(_first(record, "OpeningPrice", "開盤價", "Open"), "open_price")
    high_price = _decimal(_first(record, "HighestPrice", "最高價", "High"), "high_price")
    low_price = _decimal(_first(record, "LowestPrice", "最低價", "Low"), "low_price")
    close_price = _decimal(_first(record, "ClosingPrice", "收盤價", "Close"), "close_price")
    volume_value = _decimal(_first(record, "TradeVolume", "成交股數", "Volume"), "volume")
    turnover = _decimal(_first(record, "TradeValue", "成交金額", "Turnover"), "turnover")

    prices = (open_price, high_price, low_price, close_price)

    if volume_value is not None and volume_value != volume_value.to_integral_value():
        raise ValueError("Trading volume must be an integer number of shares.")

    negative_fields = [
        field_name
        for field_name, value in (
            ("open_price", open_price),
            ("high_price", high_price),
            ("low_price", low_price),
            ("close_price", close_price),
            ("volume", volume_value),
            ("turnover", turnover),
        )
        if value is not None and value < 0
    ]

    if negative_fields:
        quality_status = "rejected"
        quality_notes = "Negative numeric values: " + ", ".join(negative_fields)
    elif any(value is None for value in prices):
        quality_status = "warning"
        quality_notes = "One or more OHLC values are missing; record requires review."
    elif high_price < low_price or high_price < max(open_price, close_price) or low_price > min(open_price, close_price):
        quality_status = "rejected"
        quality_notes = "OHLC relationship check failed."
    else:
        quality_status = "valid"
        quality_notes = None

    canonical = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    record_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    return {
        "symbol": symbol,
        "name_zh": name,
        "trade_date": resolved_date,
        "open_price": open_price,
        "high_price": high_price,
        "low_price": low_price,
        "close_price": close_price,
        "volume": int(volume_value) if volume_value is not None else None,
        "turnover": turnover,
        "source_record_hash": record_hash,
        "raw_payload": dict(record),
        "source_published_at": None,
        "quality_status": quality_status,
        "quality_notes": quality_notes,
    }
