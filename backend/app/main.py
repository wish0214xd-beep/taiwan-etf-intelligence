import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {
        "service": "Taiwan ETF Intelligence API",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
