// Uygulama girişi: sekmeler, eğitim seçici, bağlantı yoklaması ve modların paylaştığı parçalar.

import { ApiError, api } from "./api.js";
import { el, fmt } from "./hud/hud.js";
import { phaseFor } from "./logic/episode.js";
import { otherTheme, themeButtonLabel } from "./logic/theme.js";
import { HumanMode } from "./modes/human.js";
import { LiveTraining } from "./modes/live.js";
import { TrainedAgent } from "./modes/trained.js";
import { EpisodeViewer } from "./modes/viewer.js";
import { Player } from "./player.js";
import { Scene } from "./scene/scene.js";

const $ = (selector) => document.querySelector(selector);
const store = {
  // Tarayıcıda yalnızca kolaylık için (son sekme, son eğitim); yoksa varsayılanlar kullanılır.
  get(key) { try { return localStorage.getItem(`shadow-heist:${key}`); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(`shadow-heist:${key}`, value); } catch { /* yok say */ } },
};

// ------------------------------------------------------------------ ortak parçalar
const tooltip = $("#cell-tooltip");
const app = {
  side: $("#side"),
  decisionTag: $("#decision-tag"),
  maps: null,
  // Isı haritası ayarı her sekmede ayrı hatırlanır. Öğrenmeyi gösteren sekmelerde açık, oyunu izlemeye
  // yönelik sekmelerde kapalı başlar (zemini boyayıp müzeyi örttüğü için).
  heatModes: { live: "auto", viewer: "auto", trained: "off", human: "off" },
  get heatMode() { return app.heatModes[currentMode]; },
  arrows: false,
  frame: null,

  overlay(content) {
    const overlay = $("#stage-overlay");
    overlay.hidden = content === null;
    overlay.replaceChildren(...(content ? [content] : []));
  },

  showError(title, body, hint = "") {
    $("#modal-title").textContent = title;
    $("#modal-body").textContent = body;
    $("#modal-hint").textContent = hint;
    $("#modal").hidden = false;
    $("#modal-ok").focus();
  },

  /** Geri alınamaz işlemlerden önce onay (ekran 8c). Kullanıcının cevabıyla çözülen bir Promise döner. */
  confirm(title, body, hint, okLabel) {
    $("#confirm-title").textContent = title;
    $("#confirm-body").textContent = body;
    $("#confirm-hint").textContent = hint;
    $("#confirm-ok").textContent = okLabel;
    $("#confirm-modal").hidden = false;
    $("#confirm-cancel").focus(); // Varsayılan güvenli seçenek: Enter yanlışlıkla silmesin
    return new Promise((resolve) => {
      const finish = (answer) => {
        $("#confirm-modal").hidden = true;
        $("#confirm-ok").onclick = $("#confirm-cancel").onclick = null;
        document.removeEventListener("keydown", onKey);
        resolve(answer);
      };
      const onKey = (e) => e.key === "Escape" && finish(false);
      $("#confirm-ok").onclick = () => finish(true);
      $("#confirm-cancel").onclick = () => finish(false);
      document.addEventListener("keydown", onKey);
    });
  },

  /** Bir eğitimi seçip istenen sekmede açar (Live training'in "Open in Episode viewer" düğmesi). */
  async openRun(runId, mode, episode = null) {
    pendingEpisode = episode;
    modes[currentMode]?.close?.();
    currentMode = mode;
    store.set("mode", mode);
    syncTabs();
    await loadRuns(runId);
  },

  /** Episode viewer açılırken belirli bir bölüm istendiyse onu bir kez verir. */
  takePendingEpisode() {
    const episode = pendingEpisode;
    pendingEpisode = null;
    return episode;
  },

  /**
   * Eğitim listesini yeniler (canlı eğitim başlayınca / bitince). `changedId` eğitimi yeniden
   * yazıldıysa ve şu an seçiliyse, eski verisi atılıp yeniden açılır.
   */
  async reloadRuns(changedId = null) {
    if (changedId) {
      app.cache.delete(`maps:${changedId}`);
      app.cache.delete(`eval:${changedId}`);
    }
    const currentId = current?.detail.run.id ?? null;
    await loadRuns(currentId, { reopen: currentId === null || currentId === changedId });
  },

  // Son Q-tablosunun ısı haritası ve değerlendirme sonucu: Trained agent ve Human ortak kullanır,
  // eğitim başına bir kez istenir.
  cache: new Map(),
  finalMaps(runId) {
    return app.cached(`maps:${runId}`, () => api.valueMap(runId));
  },
  evaluation(runId) {
    // Değerlendirme kaydı yoksa (404) null: panel "No saved evaluation" der.
    return app.cached(`eval:${runId}`, () => api.evaluation(runId).catch((error) => {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }));
  },
  dqnInfo() {
    // DQN eğitilmemişse (404) null: ajan seçilince panel nasıl eğitileceğini söyler.
    return app.cached("dqn", () => api.dqn().catch((error) => {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }));
  },
  cached(key, load) {
    if (!app.cache.has(key)) {
      const promise = load();
      app.cache.set(key, promise);
      promise.catch(() => app.cache.delete(key)); // Hata kalıcı olmasın: sonraki istekte yeniden dene
    }
    return app.cache.get(key);
  },

  setMaps(maps, badgeText) {
    app.maps = maps;
    const badge = $("#asof-badge");
    badge.hidden = !maps;
    badge.textContent = badgeText ?? "";
    $("#layers").hidden = !maps;
    app.refreshHeat(app.frame);
  },

  /** Isı haritasını o anki kareye ve seçili faza göre çizer (Auto: has_item'ı izler). */
  refreshHeat(frame) {
    app.frame = frame;
    const phase = app.maps ? phaseFor(app.heatMode, frame) : null;
    app.scene.setHeat(phase ? app.maps[phase] : null, app.arrows && phase !== null);
    $("#legend").hidden = phase === null;
  },
};

app.scene = new Scene($("#stage"), {
  onHoverCell(hit) {
    const phase = app.maps ? phaseFor(app.heatMode, app.frame) : null;
    if (!hit || !phase) return (tooltip.hidden = true);
    const [r, c] = hit.cell;
    const m = app.maps[phase];
    const value = m.value[r][c];
    tooltip.textContent = value === null
      ? `(${r}, ${c}) · not visited yet`
      : `(${r}, ${c}) · V ${fmt.num(value)} · visits ${fmt.int(m.visits[r][c])} · states ${m.states[r][c]}`;
    tooltip.style.left = `${hit.x + 14}px`;
    tooltip.style.top = `${hit.y + 14}px`;
    tooltip.hidden = false;
  },
});
app.player = new Player($("#player"), (k, motion) => modes[currentMode]?.showFrame?.(k, motion));
const modes = {
  live: new LiveTraining(app),
  viewer: new EpisodeViewer(app),
  trained: new TrainedAgent(app),
  human: new HumanMode(app),
};
let currentMode = store.get("mode") ?? "viewer";
let runs = [];
let current = null; // { detail, history }
let pendingEpisode = null;

$("#modal-ok").addEventListener("click", () => ($("#modal").hidden = true));

// Isı haritası menüsü (karar 4d.4): faz seçimi ve oklar tek düğmenin arkasında.
const HEAT_LABEL = { off: "Off", auto: "Auto", before: "Before treasure", after: "After treasure" };
const heatMenu = $("#heat-menu");
const heatButton = $("#heat-btn");
function setHeatMenu(open) {
  heatMenu.hidden = !open;
  heatButton.setAttribute("aria-expanded", String(open));
}
heatButton.addEventListener("click", (e) => {
  e.stopPropagation();
  setHeatMenu(heatMenu.hidden);
});
heatMenu.addEventListener("click", (e) => e.stopPropagation()); // Menü içine tıklamak menüyü kapatmasın
document.addEventListener("click", () => setHeatMenu(false));
document.addEventListener("keydown", (e) => e.key === "Escape" && setHeatMenu(false));
heatMenu.querySelectorAll("[data-heat]").forEach((b) => b.addEventListener("click", () => {
  app.heatModes[currentMode] = b.dataset.heat;
  syncSegs();
  app.refreshHeat(app.frame);
  setHeatMenu(false);
}));
$("#arrows-check").addEventListener("change", (e) => {
  app.arrows = e.target.checked;
  syncSegs();
  app.refreshHeat(app.frame);
});
function syncSegs() {
  heatMenu.querySelectorAll("[data-heat]").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.heat === app.heatMode)));
  $("#arrows-check").checked = app.arrows;
  heatButton.textContent = `Heatmap: ${HEAT_LABEL[app.heatMode]}${app.arrows && app.heatMode !== "off" ? " + arrows" : ""} ▾`;
}
syncSegs();

// Tema (karar 4d.7). İlk tema index.html'deki küçük betikle sayfa çizilmeden konur; burada yalnızca değiştirilir.
const themeButton = $("#theme-btn");
function syncTheme() {
  themeButton.textContent = themeButtonLabel(document.documentElement.dataset.theme);
}
themeButton.addEventListener("click", () => {
  const theme = otherTheme(document.documentElement.dataset.theme);
  document.documentElement.dataset.theme = theme;
  store.set("theme", theme);
  syncTheme();
  app.scene.setTheme(); // 3D sahne renklerini CSS'ten okur: müze yeni renklerle yeniden kurulur
  modes.viewer.compare.setTheme(); // Karşılaştırmanın dört sahnesi de
});
syncTheme();

// Klavye (yazı kutusundayken ve bir pencere açıkken değil): Human modunda tuşlar hamledir;
// oynatma çubuğu olan modlarda Space oynat/duraklat, ← → bir kare.
document.addEventListener("keydown", (e) => {
  if (e.target.closest("input, select, textarea") || document.querySelector(".modal:not([hidden])")) return;
  if (!modes[currentMode]) return;
  if (currentMode === "human") return current && modes.human.onKey(e);
  if (e.key === " ") { e.preventDefault(); app.player.toggle(); }
  if (e.key === "ArrowLeft") app.player.step(-1);
  if (e.key === "ArrowRight") app.player.step(1);
});

// ------------------------------------------------------------------ sekmeler
document.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", () => selectMode(b.dataset.mode)));

function selectMode(mode) {
  modes[currentMode]?.close?.();
  currentMode = mode;
  store.set("mode", mode);
  syncTabs();
  showMode();
}

function syncTabs() {
  document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", b.dataset.mode === currentMode));
}

function showMode() {
  app.overlay(null);
  syncSegs();
  app.decisionTag.hidden = true;
  app.player.clear();
  app.player.onEnd = null;
  app.setMaps(null);
  setHeatMenu(false);
  document.body.classList.toggle("no-player", currentMode === "human"); // Karar 6.3
  $("#play-hint").hidden = currentMode !== "human"; // Karar 4d.5: tuş açıklaması sahnenin köşesinde
  const failed = (error) => app.showError("Could not open this mode", error.message);
  // Live training bitmiş bir eğitime ihtiyaç duymaz: ilk eğitim de buradan başlatılır.
  if (currentMode === "live") return modes.live.open().catch(failed);
  if (!current) return showEmpty();
  app.scene.setMap(current.detail.map); // Live training sahneye kendi haritasını koymuş olabilir
  return modes[currentMode].open(current.detail, current.history).catch(failed);
}

function showEmpty() {
  // Ekran 8a: hiç bitmiş eğitim yok.
  app.player.clear();
  app.setMaps(null);
  app.side.replaceChildren(el("section", { class: "sec placeholder" }, el("b", {}, "Nothing here yet"), el("p", {}, "This tab shows a finished training run.")));
  app.overlay(el("div", { class: "box" },
    el("b", {}, "No trained runs found"),
    el("p", { class: "muted" }, "This tab needs a finished training run in models/. Start one in the Train tab, or from a terminal:"),
    el("code", {}, "python -m shadow_heist.cli.train --level level_02 --episodes 50000"),
    el("p", { class: "muted" }, "Then reload this page.")));
}

// ------------------------------------------------------------------ eğitim seçici
const select = $("#run-select");
select.addEventListener("change", () => selectRun(select.value));

function runLabel(r) {
  const state = !r.complete ? " (incomplete)" : r.stopped_at !== null ? ` (stopped at ${fmt.int(r.stopped_at)})` : "";
  return `${r.level} · seed${r.seed}${r.guard_enabled ? "" : " · no guard"}${state}`;
}

/** `reopen: false`: seçim değişmediyse açık sekme yeniden kurulmaz (yalnızca liste yenilenir). */
async function loadRuns(preferredId = null, { reopen = true } = {}) {
  runs = await api.runs();
  select.replaceChildren(...runs.map((r) => el("option", { value: r.id, disabled: !r.complete }, runLabel(r))));
  const complete = runs.filter((r) => r.complete);
  const preferred = [preferredId, store.get("run"), "level_02_seed0"].find((id) => complete.some((r) => r.id === id));
  const choice = preferred ?? complete[0]?.id;
  select.disabled = !choice;
  if (!choice) {
    select.append(el("option", { selected: true }, "none"));
    current = null;
    return showMode();
  }
  select.value = choice;
  if (!reopen && current?.detail.run.id === choice) return;
  await selectRun(choice);
}

async function selectRun(id) {
  store.set("run", id);
  app.overlay(el("div", { class: "box" }, el("div", { class: "spinner" }), el("b", {}, "Loading training run…")));
  try {
    const [detail, history] = await Promise.all([api.run(id), api.history(id)]);
    current = { detail, history };
  } catch (error) {
    app.overlay(null);
    return app.showError("Could not open this training run", error.message);
  }
  modes.viewer.episode = null;
  Object.values(modes).forEach((mode) => mode.runChanged?.());
  app.scene.setMap(current.detail.map);
  showMode();
}

// ------------------------------------------------------------------ bağlantı (karar 6.4)
let online = null;
async function checkConnection() {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 1500);
  let ok = true;
  try {
    await api.health(controller.signal);
  } catch {
    ok = false;
  }
  clearTimeout(timeout);
  if (ok !== online) {
    online = ok;
    $("#offline-banner").hidden = ok;
    document.body.classList.toggle("offline", !ok);
    $("#conn").hidden = ok; // Bağlantı yalnızca koptuğunda söylenir
  }
}
setInterval(checkConnection, 2000);

// ------------------------------------------------------------------ başlangıç
syncTabs();
await checkConnection();
loadRuns().catch((error) => app.showError("Could not load training runs", error.message));
