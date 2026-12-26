from collections.abc import Iterator
import os
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app, list_instruments


@pytest.fixture
def api_test_context() -> Iterator[tuple[TestClient, Any]]:
    """Run the API against an isolated in-memory SQLite database."""
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE data_sources (
                    id INTEGER PRIMARY KEY,
                    code TEXT NOT NULL,
                    enabled BOOLEAN NOT NULL,
                    usage_terms_reviewed BOOLEAN NOT NULL,
                    public_redistribution_approved BOOLEAN NOT NULL,
                    authorization_confirmed_at TEXT
                )
                """
            )
        )
        connection.execute(
            text(
                """
                CREATE TABLE instruments (
                    symbol TEXT PRIMARY KEY,
                    name_zh TEXT NOT NULL,
                    name_en TEXT,
                    instrument_type TEXT NOT NULL,
                    exchange_code TEXT NOT NULL,
                    listing_date DATE,
                    delisting_date DATE,
                    is_active BOOLEAN NOT NULL
                )
                """
            )
        )
        connection.execute(
            text(
                """
                CREATE TABLE daily_quotes (
                    id INTEGER PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    trade_date DATE NOT NULL,
                    open_price NUMERIC,
                    high_price NUMERIC,
                    low_price NUMERIC,
                    close_price NUMERIC,
                    volume BIGINT,
                    turnover NUMERIC,
                    source_id INTEGER NOT NULL,
                    source_published_at TEXT,
                    fetched_at TEXT NOT NULL,
                    quality_status TEXT NOT NULL,
                    source_record_hash TEXT NOT NULL,
                    quality_notes TEXT
                )
                """
            )
        )

    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db() -> Iterator[Any]:
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, TestSessionLocal
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def _insert_instrument(
    session_factory: Any,
    *,
    symbol: str,
    name_zh: str,
    name_en: str | None = None,
    instrument_type: str = "ETF",
    exchange_code: str = "TWSE",
    is_active: bool = True,
) -> None:
    with session_factory.begin() as db:
        db.execute(
            text(
                """
                INSERT INTO instruments (
                    symbol,
                    name_zh,
                    name_en,
                    instrument_type,
                    exchange_code,
                    is_active
                )
                VALUES (
                    :symbol,
                    :name_zh,
                    :name_en,
                    :instrument_type,
                    :exchange_code,
                    :is_active
                )
                """
            ),
            {
                "symbol": symbol,
                "name_zh": name_zh,
                "name_en": name_en,
                "instrument_type": instrument_type,
                "exchange_code": exchange_code,
                "is_active": is_active,
            },
        )


def _insert_source(
    session_factory: Any,
    *,
    source_id: int,
    code: str,
    enabled: bool,
    terms_reviewed: bool,
    redistribution_approved: bool,
    authorization_confirmed_at: str | None,
) -> None:
    with session_factory.begin() as db:
        db.execute(
            text(
                """
                INSERT INTO data_sources (
                    id,
                    code,
                    enabled,
                    usage_terms_reviewed,
                    public_redistribution_approved,
                    authorization_confirmed_at
                )
                VALUES (
                    :id,
                    :code,
                    :enabled,
                    :terms_reviewed,
                    :redistribution_approved,
                    :authorization_confirmed_at
                )
                """
            ),
            {
                "id": source_id,
                "code": code,
                "enabled": enabled,
                "terms_reviewed": terms_reviewed,
                "redistribution_approved": redistribution_approved,
                "authorization_confirmed_at": authorization_confirmed_at,
            },
        )


def _insert_quote(
    session_factory: Any,
    *,
    quote_id: int,
    source_id: int,
    trade_date: str,
    close_price: str,
    quality_status: str = "valid",
) -> None:
    with session_factory.begin() as db:
        db.execute(
            text(
                """
                INSERT INTO daily_quotes (
                    id,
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
                    fetched_at,
                    quality_status,
                    source_record_hash,
                    quality_notes
                )
                VALUES (
                    :id,
                    '0050',
                    :trade_date,
                    60.0,
                    61.0,
                    59.0,
                    :close_price,
                    1000,
                    60000,
                    :source_id,
                    NULL,
                    '2026-12-26T00:00:00+00:00',
                    :quality_status,
                    :source_record_hash,
                    NULL
                )
                """
            ),
            {
                "id": quote_id,
                "source_id": source_id,
                "trade_date": trade_date,
                "close_price": close_price,
                "quality_status": quality_status,
                "source_record_hash": f"test-hash-{quote_id}",
            },
        )


def test_quotes_api_exposes_only_authorized_valid_data(
    api_test_context: tuple[TestClient, Any],
) -> None:
    client, session_factory = api_test_context
    _insert_source(
        session_factory,
        source_id=1,
        code="APPROVED_TEST_SOURCE",
        enabled=True,
        terms_reviewed=True,
        redistribution_approved=True,
        authorization_confirmed_at="2026-12-25T00:00:00+00:00",
    )
    _insert_source(
        session_factory,
        source_id=2,
        code="UNAPPROVED_TEST_SOURCE",
        enabled=False,
        terms_reviewed=False,
        redistribution_approved=False,
        authorization_confirmed_at=None,
    )

    _insert_quote(
        session_factory,
        quote_id=1,
        source_id=1,
        trade_date="2026-12-24",
        close_price="60.5",
    )
    _insert_quote(
        session_factory,
        quote_id=2,
        source_id=1,
        trade_date="2026-12-23",
        close_price="59.5",
    )
    _insert_quote(
        session_factory,
        quote_id=3,
        source_id=2,
        trade_date="2026-12-25",
        close_price="999.0",
    )
    _insert_quote(
        session_factory,
        quote_id=4,
        source_id=1,
        trade_date="2026-12-26",
        close_price="1.0",
        quality_status="rejected",
    )
    _insert_quote(
        session_factory,
        quote_id=5,
        source_id=1,
        trade_date="2026-12-27",
        close_price="2.0",
        quality_status="warning",
    )

    response = client.get("/api/v1/market-data/quotes/0050")

    assert response.status_code == 200
    payload = response.json()
    assert payload["symbol"] == "0050"
    assert payload["count"] == 2
    assert payload["data_status"] == "available"
    assert [row["trade_date"] for row in payload["data"]] == [
        "2026-12-24",
        "2026-12-23",
    ]
    assert all(row["source_code"] == "APPROVED_TEST_SOURCE" for row in payload["data"])
    assert all(row["quality_status"] == "valid" for row in payload["data"])
    assert all(row["close_price"] != 999.0 for row in payload["data"])


def test_quotes_api_returns_no_data_when_no_approved_quotes_exist(
    api_test_context: tuple[TestClient, Any],
) -> None:
    client, session_factory = api_test_context
    _insert_source(
        session_factory,
        source_id=1,
        code="DISABLED_SOURCE",
        enabled=False,
        terms_reviewed=False,
        redistribution_approved=False,
        authorization_confirmed_at=None,
    )
    _insert_quote(
        session_factory,
        quote_id=1,
        source_id=1,
        trade_date="2026-12-25",
        close_price="60.0",
    )

    response = client.get("/api/v1/market-data/quotes/0050")

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 0
    assert payload["data_status"] == "not_available"
    assert payload["data"] == []
    assert payload["message"]


def test_quotes_api_validates_symbol_and_limit(
    api_test_context: tuple[TestClient, Any],
) -> None:
    client, _ = api_test_context

    invalid_symbol = client.get("/api/v1/market-data/quotes/AB#0")
    invalid_limit = client.get("/api/v1/market-data/quotes/0050?limit=501")

    assert invalid_symbol.status_code == 422
    assert invalid_limit.status_code == 422


def test_source_status_stays_disabled_pending_permission_review(
    api_test_context: tuple[TestClient, Any],
) -> None:
    client, _ = api_test_context

    response = client.get("/api/v1/market-data/sources")

    assert response.status_code == 200
    source = response.json()["sources"][0]
    assert source["enabled"] is False
    assert source["usage_terms_reviewed"] is False
    assert source["public_redistribution_approved"] is False



def test_instruments_api_lists_active_records_from_database(
    api_test_context: tuple[TestClient, Any],
) -> None:
    client, session_factory = api_test_context
    _insert_instrument(
        session_factory,
        symbol="0050",
        name_zh="元大台灣50",
        name_en="Yuanta Taiwan Top 50 ETF",
    )
    _insert_instrument(
        session_factory,
        symbol="0051",
        name_zh="元大中型100",
    )
    _insert_instrument(
        session_factory,
        symbol="0052",
        name_zh="富邦科技",
        is_active=False,
    )

    response = client.get("/api/v1/instruments")

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 2
    assert [item["symbol"] for item in payload["data"]] == ["0050", "0051"]
    assert payload["data"][0]["name_zh"] == "元大台灣50"
    assert all(item["symbol"] != "0052" for item in payload["data"])


def test_instruments_api_searches_by_symbol_and_chinese_name(
    api_test_context: tuple[TestClient, Any],
) -> None:
    client, session_factory = api_test_context
    _insert_instrument(
        session_factory,
        symbol="0050",
        name_zh="元大台灣50",
    )
    _insert_instrument(
        session_factory,
        symbol="0051",
        name_zh="元大中型100",
    )

    symbol_response = client.get("/api/v1/instruments", params={"q": "0050"})
    name_response = client.get("/api/v1/instruments", params={"q": "中型"})

    assert symbol_response.status_code == 200
    assert [item["symbol"] for item in symbol_response.json()["data"]] == ["0050"]
    assert name_response.status_code == 200
    assert [item["symbol"] for item in name_response.json()["data"]] == ["0051"]


def test_instruments_api_validates_limit(
    api_test_context: tuple[TestClient, Any],
) -> None:
    client, _ = api_test_context

    response = client.get("/api/v1/instruments", params={"limit": 201})

    assert response.status_code == 422


def test_instruments_search_uses_postgresql_typed_predicates() -> None:
    """Exercise the production search SQL against PostgreSQL, not only SQLite."""
    if os.getenv("RUN_POSTGRES_INTEGRATION_TESTS") != "1":
        pytest.skip("PostgreSQL integration test is enabled in CI only.")

    database_url = os.getenv("DATABASE_URL", "")
    if not database_url.startswith("postgresql"):
        pytest.fail("PostgreSQL integration test requires a PostgreSQL DATABASE_URL.")

    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            db = Session(
                bind=connection,
                autoflush=False,
                autocommit=False,
            )
            try:
                connection.execute(
                    text(
                        """
                        CREATE TEMPORARY TABLE instruments (
                            symbol VARCHAR(30) PRIMARY KEY,
                            name_zh VARCHAR(200) NOT NULL,
                            name_en VARCHAR(200),
                            instrument_type VARCHAR(20) NOT NULL,
                            exchange_code VARCHAR(20) NOT NULL,
                            listing_date DATE,
                            delisting_date DATE,
                            is_active BOOLEAN NOT NULL
                        )
                        """
                    )
                )
                connection.execute(
                    text(
                        """
                        INSERT INTO instruments (
                            symbol, name_zh, name_en,
                            instrument_type, exchange_code, is_active
                        )
                        VALUES (
                            '0050', '元大台灣50', 'Yuanta Taiwan Top 50 ETF',
                            'ETF', 'TWSE', TRUE
                        )
                        """
                    )
                )

                search_result = list_instruments(
                    q="0050",
                    limit=50,
                    db=db,
                )
                all_result = list_instruments(
                    q=None,
                    limit=50,
                    db=db,
                )

                assert search_result["count"] == 1
                assert search_result["data"][0]["symbol"] == "0050"
                assert all_result["count"] == 1
                assert all_result["query"] is None
            finally:
                db.close()
                transaction.rollback()
    finally:
        engine.dispose()
