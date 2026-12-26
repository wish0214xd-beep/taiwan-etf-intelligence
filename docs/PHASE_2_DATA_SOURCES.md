# Phase 2 — Market data sources and usage controls

## Initial instrument

- Symbol: `0050`
- Name: 元大台灣50
- Market: TWSE
- Instrument type: ETF

## Candidate source: TWSE OpenAPI

- API catalogue: https://openapi.twse.com.tw/
- Base URL: https://openapi.twse.com.tw/v1
- Candidate daily snapshot: `GET /exchangeReport/STOCK_DAY_ALL`
- Snapshot type: latest daily market snapshot, not a historical backfill API and not a real-time feed.
- The ingestion system must retain the exact source payload, fetch timestamp, resolved trade date, source record hash, and quality result.

The public OpenAPI catalogue documents the exchange API and endpoint names. A daily snapshot can support a growing local history only after it is collected on each trading day. It must not be described as one-second real-time data.

## Usage and redistribution gate

TWSE's information-services Q&A states that market information is publicly viewable, but real-time information is supplied through contracted information companies. It also says that value-added information transmitted, broadcast, or provided for use by others requires TWSE consent and a written contract, except where it is solely for the user's own use.

Because this project is intended to become a public platform, the project must not assume that public API access automatically grants permission to republish market data. The source is therefore marked:

- `enabled = false`
- `usage_terms_reviewed = false`
- `public_redistribution_approved = false`

Do not turn on automated ingestion or public display until the current OpenAPI usage terms and the project's intended redistribution are confirmed with TWSE or the relevant data provider in writing.

Official references:
- TWSE OpenAPI catalogue: https://openapi.twse.com.tw/
- TWSE Information Services Q&A: https://www.twse.com.tw/en/products/information/qa.html
- TWSE Data E-Shop (historical and end-of-day data products): https://eshop.twse.com.tw/en/

## Current implementation boundary

The current engineering increment provides a pure normalizer, a gated writer, a raw-source archive table, and tests. It does not call the exchange or expose quote values publicly. The normalizer requires a trade date from a verified source/context, rejects non-finite and negative numeric values, and marks malformed OHLC relationships rejected. When a source is authorized, the writer archives the raw JSON payload and quality result; rejected records are retained for review but are not promoted into normalized daily quotes. The actual provider field mapping and legal gate must be verified before live ingestion is enabled.

## Acceptance criteria for this increment

1. A 0050 record can be normalized from a fixture.
2. ROC and Gregorian dates are parsed deterministically.
3. Other symbols are ignored.
4. Missing trade dates fail closed.
5. Invalid OHLC relationships are marked rejected.
6. API source catalogue clearly reports that ingestion and redistribution are not approved.
7. Raw source JSON and quality outcomes have a dedicated archive schema.
8. Rejected observations are retained in the raw archive but are excluded from normalized public quote records.
