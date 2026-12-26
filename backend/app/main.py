import os

from fastapi import Depends, FastAPI, Path as PathParam, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db

APP_VERSION = "0.1.0"
DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]

app = FastAPI(
    title="Taiwan ETF Intelligence API",
    description="台股 ETF 智慧市場研究平台的後端 API。",
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.get("/api/v1/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Return API process health; this endpoint does not imply market data is connected."""
    return {
        "status": "ok",
        "service": "taiwan-etf-intelligence-api",
        "version": APP_VERSION,
    }


@app.get("/api/v1/market-data/sources", tags=["Market Data"])
def market_data_sources() -> dict[str, object]:
    """Describe configured sources without implying that data ingestion is enabled."""
    return {
        "sources": [
            {
                "code": "TWSE_OPENAPI",
                "name": "臺灣證券交易所 OpenAPI",
                "base_url": "https://openapi.twse.com.tw/v1",
                "dataset": "/exchangeReport/STOCK_DAY_ALL",
                "refresh_type": "latest_daily_snapshot",
                "enabled": False,
                "usage_terms_reviewed": False,
                "public_redistribution_approved": False,
                "note": "尚未完成公開再散布授權確認；目前不啟用自動擷取。",
            }
        ]
    }


@app.get("/api/v1/instruments", tags=["Instruments"])
def list_instruments(
    q: str | None = Query(None, min_length=1, max_length=100),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """List active ETF/instrument master records stored in the local database."""
    normalized_query = q.strip() if q and q.strip() else None

    conditions = ["is_active = TRUE"]
    params: dict[str, object] = {"limit": limit}

    if normalized_query:
        conditions.append("""
            (
                LOWER(symbol) LIKE LOWER(:pattern)
                OR LOWER(name_zh) LIKE LOWER(:pattern)
                OR LOWER(COALESCE(name_en, '')) LIKE LOWER(:pattern)
            )
        """)
        params["pattern"] = f"%{normalized_query}%"

    where_clause = " AND ".join(conditions)

    rows = db.execute(
        text(f"""
            SELECT
                symbol,
                name_zh,
                name_en,
                instrument_type,
                exchange_code,
                listing_date,
                delisting_date
            FROM instruments
            WHERE {where_clause}
            ORDER BY symbol ASC
            LIMIT :limit
        """),
        params,
    ).mappings().all()

    data = [dict(row) for row in rows]
    return {
        "count": len(data),
        "query": normalized_query,
        "data": data,
    }


@app.get("/api/v1/market-data/quotes/{symbol}", tags=["Market Data"])
def public_market_quotes(
    symbol: str = PathParam(
        ...,
        min_length=4,
        max_length=6,
        pattern=r"^[0-9A-Z]{4,6}$",
        description="臺灣市場商品代號，例如 0050。",
    ),
    limit: int = Query(30, ge=1, le=500),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return only valid quotes backed by an enabled, approved public data source.

    This endpoint intentionally returns no rows for sources that have not passed
    the terms-review, public-redistribution, and authorization timestamp checks.
    """
    rows = db.execute(
        text(
            """
            SELECT
                dq.symbol,
                dq.trade_date,
                dq.open_price,
                dq.high_price,
                dq.low_price,
                dq.close_price,
                dq.volume,
                dq.turnover,
                dq.source_published_at,
                dq.fetched_at,
                dq.quality_status,
                ds.code AS source_code
            FROM daily_quotes AS dq
            INNER JOIN data_sources AS ds
                ON ds.id = dq.source_id
            WHERE dq.symbol = :symbol
              AND dq.quality_status = 'valid'
              AND ds.enabled = TRUE
              AND ds.usage_terms_reviewed = TRUE
              AND ds.public_redistribution_approved = TRUE
              AND ds.authorization_confirmed_at IS NOT NULL
            ORDER BY dq.trade_date DESC
            LIMIT :limit
            """
        ),
        {"symbol": symbol, "limit": limit},
    ).mappings().all()

    quotes = [dict(row) for row in rows]
    return {
        "symbol": symbol,
        "count": len(quotes),
        "data_status": "available" if quotes else "not_available",
        "data": quotes,
        "message": None
        if quotes
        else "目前沒有符合公開授權及資料品質條件的行情資料。",
    }


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {
        "service": "Taiwan ETF Intelligence API",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
