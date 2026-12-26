from sqlalchemy import text

from app.database import SessionLocal


ETF = {
    "symbol": "0050",
    "name_zh": "元大台灣50",
    "name_en": "Yuanta Taiwan Top 50 ETF",
    "instrument_type": "ETF",
    "exchange_code": "TWSE",
    "is_active": True,
}


def initialize_etf():
    with SessionLocal.begin() as db:
        db.execute(
            text("""
                INSERT INTO instruments (
                    symbol,
                    name_zh,
                    name_en,
                    instrument_type,
                    exchange_code,
                    is_active,
                    metadata
                )
                VALUES (
                    :symbol,
                    :name_zh,
                    :name_en,
                    :instrument_type,
                    :exchange_code,
                    :is_active,
                    CAST(:metadata AS jsonb)
                )
                ON CONFLICT (symbol) DO NOTHING
            """),
            {**ETF, "metadata": '{"data_status": "basic_info_only"}'},
        )

        result = db.execute(
            text("""
                SELECT symbol, name_zh, instrument_type,
                       exchange_code, is_active
                FROM instruments
                WHERE symbol = :symbol
            """),
            {"symbol": ETF["symbol"]},
        )

        return result.mappings().one()


if __name__ == "__main__":
    etf = initialize_etf()
    print("ETF INITIALIZED")
    print(dict(etf))
