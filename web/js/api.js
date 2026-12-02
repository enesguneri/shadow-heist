// Sunucunun REST uç noktaları (karar 8.1). Hata durumunda okunabilir bir mesajla ApiError fırlatır.

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function getJson(path, signal) {
  let response;
  try {
    response = await fetch(path, { signal, headers: { Accept: "application/json" } });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError(0, "The server did not answer. Is `python -m shadow_heist.cli.serve` still running?");
  }
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      detail = (await response.json()).detail ?? detail;
    } catch {
      /* gövde JSON değil: durum kodu yeterli */
    }
    throw new ApiError(response.status, detail);
  }
  return response.json();
}

export const api = {
  health: (signal) => getJson("/api/health", signal),
  runs: () => getJson("/api/runs"),
  run: (id) => getJson(`/api/runs/${encodeURIComponent(id)}`),
  history: (id) => getJson(`/api/runs/${encodeURIComponent(id)}/history`),
  valueMap: (id) => getJson(`/api/runs/${encodeURIComponent(id)}/value-map`),
  episode: (id, n, signal) => getJson(`/api/runs/${encodeURIComponent(id)}/episodes/${n}`, signal),
};
