from sqlalchemy import text

from app.database import SessionLocal


class DataIngestionError(Exception):
    pass


ALLOWED_RECORD_FIELDS = (
    "symbol",
    "trade_date",
    "open_price",
    "high_price",
    "low_price",
    "close_price",
    "volume",
    "turnover",
    "source_record_hash",
    "quality_status",
    "quality_notes",
)


def save_market_record(
    record: dict,
    source_code: str = "TWSE_OPENAPI",
) -> dict:
    if not isinstance(record, dict):
        raise DataIngestionError("行情資料格式錯誤。")

    if record.get("quality_status") not in ("valid", "warning"):
        raise DataIngestionError("資料品質不合格，拒絕寫入。")

    required = (
        "symbol",
        "trade_date",
        "source_record_hash",
        "quality_status",
    )

    if any(record.get(key) is None or record.get(key) == "" for key in required):
        raise DataIngestionError("行情資料缺少必要欄位。")

    # Copy only known database fields; ignore untrusted extra input keys.
    params = {key: record.get(key) for key in ALLOWED_RECORD_FIELDS}

    with SessionLocal.begin() as db:
        source = db.execute(
            text(
                """
                SELECT id
                FROM data_sources
                WHERE code = :code
                  AND enabled = TRUE
                  AND usage_terms_reviewed = TRUE
                  AND public_redistribution_approved = TRUE
                  AND authorization_confirmed_at IS NOT NULL
                """
            ),
            {"code": source_code},
        ).mappings().first()

        if source is None:
            raise DataIngestionError(
                "資料來源未通過啟用及公開再散布授權檢查。"
            )

        instrument = db.execute(
            text(
                """
                SELECT symbol
                FROM instruments
                WHERE symbol = :symbol
                  AND is_active = TRUE
                """
            ),
            {"symbol": params["symbol"]},
        ).first()

        if instrument is None:
            raise DataIngestionError("ETF 商品不存在或未啟用。")

        params["source_id"] = source["id"]
        result = db.execute(
            text(
                """
                INSERT INTO daily_quotes (
                    symbol,
                    trade_date,
                    open_price,
                    high_price,
                    low_price,
                    close_price,
                    volume,
                    turnover,
                    source_id,
                    source_record_hash,
                    quality_status,
                    quality_notes
                )
                VALUES (
                    :symbol,
                    :trade_date,
                    :open_price,
                    :high_price,
                    :low_price,
                    :close_price,
                    :volume,
                    :turnover,
                    :source_id,
                    :source_record_hash,
                    :quality_status,
                    :quality_notes
                )
                ON CONFLICT (
                    symbol,
                    trade_date,
                    source_id,
                    source_record_hash
                ) DO NOTHING
                RETURNING id
                """
            ),
            params,
        )

        inserted = result.scalar_one_or_none()

        return {
            "status": "inserted" if inserted else "duplicate",
            "id": inserted,
            "symbol": params["symbol"],
        }
