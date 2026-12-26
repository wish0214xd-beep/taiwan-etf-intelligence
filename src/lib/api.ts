export interface ApiHealth {
  status: "ok" | "error";
  service: string;
  version: string;
}

export interface MarketQuote {
  symbol: string;
  trade_date: string;
  open_price: number | null;
  high_price: number | null;
  low_price: number | null;
  close_price: number | null;
  volume: number | null;
  turnover: number | null;
  source_published_at: string | null;
  fetched_at: string;
  quality_status: "valid";
  source_code: string;
}

export interface EtfQuotesResponse {
  symbol: string;
  count: number;
  data_status: "available" | "not_available";
  data: MarketQuote[];
  message: string | null;
}

export interface Instrument {
  symbol: string;
  name_zh: string;
  name_en: string | null;
  instrument_type: string;
  exchange_code: string;
  listing_date: string | null;
  delisting_date: string | null;
}

export interface InstrumentsResponse {
  count: number;
  query: string | null;
  data: Instrument[];
}

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ??
  "http://127.0.0.1:8000";

export async function fetchApiHealth(
  signal?: AbortSignal,
): Promise<ApiHealth> {
  const response = await fetch(`${API_BASE_URL}/api/v1/health`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });

  if (!response.ok) {
    throw new Error(`API 回應失敗（HTTP ${response.status}）`);
  }

  return (await response.json()) as ApiHealth;
}

export async function fetchEtfQuotes(
  symbol: string,
  limit = 10,
  signal?: AbortSignal,
): Promise<EtfQuotesResponse> {
  const safeSymbol = encodeURIComponent(symbol);
  const response = await fetch(
    `${API_BASE_URL}/api/v1/market-data/quotes/${safeSymbol}?limit=${limit}`,
    {
      method: "GET",
      headers: { Accept: "application/json" },
      signal,
    },
  );

  if (!response.ok) {
    throw new Error(`行情 API 回應失敗（HTTP ${response.status}）`);
  }

  return (await response.json()) as EtfQuotesResponse;
}

export async function fetchInstruments(
  query?: string,
  limit = 20,
  signal?: AbortSignal,
): Promise<InstrumentsResponse> {
  const params = new URLSearchParams({ limit: String(limit) });
  const normalizedQuery = query?.trim();
  if (normalizedQuery) params.set("q", normalizedQuery);

  const response = await fetch(
    `${API_BASE_URL}/api/v1/instruments?${params.toString()}`,
    {
      method: "GET",
      headers: { Accept: "application/json" },
      signal,
    },
  );

  if (!response.ok) {
    throw new Error(`ETF 商品目錄查詢失敗（HTTP ${response.status}）`);
  }

  return (await response.json()) as InstrumentsResponse;
}
