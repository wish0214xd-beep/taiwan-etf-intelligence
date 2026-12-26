import json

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
    "raw_payload",
    "source_published_at",
    "quality_status",
    "quality_notes",
)


def save_market_record(
    record: dict,
    source_code: str = "TWSE_OPENAPI",
    *,
    dataset_name: str = "daily_quotes",
    ingestion_run_id: int | None = None,
) -> dict:
    """Archive the source row, then store its normalized quote when acceptable.

    Rejected records are retained in raw_market_records for audit and quality
    review, but are never inserted into daily_quotes. The source must still pass
    the explicit enablement and public-redistribution authorization gate.
    """
    if not isinstance(record, dict):
        raise DataIngestionError("行情資料格式錯誤。")

    quality_status = record.get("quality_status")
    if quality_status not in ("valid", "warning", "rejected"):
        raise DataIngestionError("資料品質狀態不合法，拒絕寫入。")

    required = (
        "symbol",
        "trade_date",
        "source_record_hash",
        "quality_status",
        "raw_payload",
    )
    if any(record.get(key) is None or record.get(key) == "" for key in required):
        raise DataIngestionError("行情資料缺少必要欄位。")

    if not isinstance(record["raw_payload"], dict):
        raise DataIngestionError("來源原始資料必須是 JSON 物件。")

    if not isinstance(dataset_name, str) or not dataset_name.strip():
        raise DataIngestionError("資料集名稱不可為空。")

    # Copy only known normalized fields; raw payload is serialized separately.
    params = {key: record.get(key) for key in ALLOWED_RECORD_FIELDS}
    raw_payload_json = json.dumps(
        params["raw_payload"],
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )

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

        if ingestion_run_id is not None:
            run = db.execute(
                text(
                    """
                    SELECT id
                    FROM ingestion_runs
                    WHERE id = :run_id
                      AND source_id = :source_id
                      AND dataset_name = :dataset_name
                      AND status = 'running'
                    """
                ),
                {
                    "run_id": ingestion_run_id,
                    "source_id": source["id"],
                    "dataset_name": dataset_name,
                },
            ).first()

            if run is None:
                raise DataIngestionError("資料匯入批次不存在或狀態不允許寫入。")

        raw_result = db.execute(
            text(
                """
                INSERT INTO raw_market_records (
                    ingestion_run_id,
                    source_id,
                    dataset_name,
                    symbol,
                    source_trade_date,
                    source_published_at,
                    source_record_hash,
                    raw_payload,
                    quality_status,
                    quality_notes
                )
                VALUES (
                    :ingestion_run_id,
                    :source_id,
                    :dataset_name,
                    :symbol,
                    :source_trade_date,
                    :source_published_at,
                    :source_record_hash,
                    CAST(:raw_payload AS JSONB),
                    :quality_status,
                    :quality_notes
                )
                ON CONFLICT (
                    source_id,
                    dataset_name,
                    source_record_hash
                ) DO NOTHING
                RETURNING id
                """
            ),
            {
                "ingestion_run_id": ingestion_run_id,
                "source_id": source["id"],
                "dataset_name": dataset_name,
                "symbol": params["symbol"],
                "source_trade_date": params["trade_date"],
                "source_published_at": params["source_published_at"],
                "source_record_hash": params["source_record_hash"],
                "raw_payload": raw_payload_json,
                "quality_status": quality_status,
                "quality_notes": params["quality_notes"],
            },
        )
        raw_record_id = raw_result.scalar_one_or_none()

        if quality_status == "rejected":
            return {
                "status": "rejected",
                "id": raw_record_id,
                "raw_record_id": raw_record_id,
                "symbol": params["symbol"],
            }

        quote_params = {
            "symbol": params["symbol"],
            "trade_date": params["trade_date"],
            "open_price": params["open_price"],
            "high_price": params["high_price"],
            "low_price": params["low_price"],
            "close_price": params["close_price"],
            "volume": params["volume"],
            "turnover": params["turnover"],
            "source_id": source["id"],
            "source_published_at": params["source_published_at"],
            "source_record_hash": params["source_record_hash"],
            "quality_status": quality_status,
            "quality_notes": params["quality_notes"],
        }

        quote_result = db.execute(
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
                    source_published_at,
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
                    :source_published_at,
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
            quote_params,
        )

        inserted = quote_result.scalar_one_or_none()

        return {
            "status": "inserted" if inserted else "duplicate",
            "id": inserted,
            "raw_record_id": raw_record_id,
            "symbol": params["symbol"],
        }
