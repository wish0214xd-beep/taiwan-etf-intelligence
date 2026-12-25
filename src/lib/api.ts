export interface ApiHealth {
  status: "ok" | "error";
  service: string;
  version: string;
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
