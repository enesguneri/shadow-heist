// Sunucunun REST uç noktaları (karar 8.1). Hata durumunda okunabilir bir mesajla ApiError fırlatır.

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function getJson(path, signal, init = {}) {
  let response;
  try {
    response = await fetch(path, { signal, ...init, headers: { Accept: "application/json", ...init.headers } });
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
  evaluation: (id) => getJson(`/api/runs/${encodeURIComponent(id)}/evaluation`),
  // Sprint 4a-2
  play: (run, agent, seed, museum, signal) => postJson("/api/play", { run, agent, seed, museum }, signal),
  // Sprint 4e: eğitimin bir anındaki Q-tablosuyla oynatma ve aşamaların test sonuçları
  playStage: (run, episode, seed, signal) => postJson("/api/play", { run, agent: "q-learning", seed, episode }, signal),
  stages: (id) => getJson(`/api/runs/${encodeURIComponent(id)}/stages`),
  dqn: () => getJson("/api/dqn"),
  humanNew: (run, seed) => postJson("/api/human", { run, seed, advice: true }),
  humanStep: (id, action) => postJson(`/api/human/${encodeURIComponent(id)}/step`, { action, advice: true }),
  // Sprint 4a-3
  levels: () => getJson("/api/levels"),
  trainingTarget: (level, seed, guardEnabled) =>
    getJson(`/api/training/target?${new URLSearchParams({ level, seed, guard_enabled: guardEnabled })}`),
  training: () => getJson("/api/training"),
  startTraining: (request) => postJson("/api/training", request),
  trainingControl: (action) => postJson(`/api/training/${action}`, {}),
  trainingSpeed: (speed, sampleEvery) =>
    getJson("/api/training/speed", undefined, jsonInit("PUT", { speed, sample_every: sampleEvery })),
  trainingAdvance: (episode) => postJson(`/api/training/advance?episode=${episode}`, {}),
  trainingSample: () => getJson("/api/training/sample"),
};

function jsonInit(method, body) {
  return { method, body: JSON.stringify(body), headers: { "Content-Type": "application/json" } };
}

function postJson(path, body, signal) {
  return getJson(path, signal, jsonInit("POST", body));
}
