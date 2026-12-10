// Episode viewer (kararlar 3.1–3.6, ekranlar 4, 5, 8d).

import { api } from "../api.js";
import { outcomeChart } from "../hud/chart.js";
import { el, fmt, renderDecisionTag, renderGuard, renderQPanel } from "../hud/hud.js";
import { decisionAt } from "../logic/episode.js";
import {
  OUTCOME_FILTERS,
  filterEpisodes,
  pageContaining,
  pageCount,
  pageOf,
  parseEpisodeInput,
  quickJumps,
  replayPlan,
} from "../logic/history.js";

const OUTCOME_LABEL = { all: "All", escaped: "Escaped", detected: "Detected", caught: "Caught", timeout: "Timeout" };

export class EpisodeViewer {
  constructor(app) {
    this.app = app; // main.js'teki ortak parçalar: scene, player, side, overlay, showError, refreshHeat
    this.filter = "all";
    this.page = 0;
    this.episode = null;
    this.request = null;
  }

  /** Seçili eğitim değişince (ya da sekmeye girilince) paneli kurar. */
  async open(run, history) {
    this.run = run;
    this.history = history;
    this.filtered = filterEpisodes(history, this.filter);
    this.renderPanel();
    const pending = this.app.takePendingEpisode();
    if (pending !== null && pending < history.outcome.length) {
      await this.load(pending); // Live training'in grafiğinden tıklanan bölüm
    } else if (this.episode === null || this.episode >= history.outcome.length) {
      const jumps = quickJumps(history);
      await this.load(jumps.firstEscape ?? jumps.last);
    } else {
      this.showLoaded();
    }
  }

  close() {
    this.request?.abort();
  }

  renderPanel() {
    const side = this.app.side;
    side.replaceChildren();
    const jumps = quickJumps(this.history);

    this.chart = outcomeChart(this.history, (n) => this.load(n));
    const chartSec = el("section", { class: "sec" }, el("h4", {}, "Whole run · click to open an episode"), ...this.chart.nodes);

    const goto = el("input", { class: "input", placeholder: "Go to episode…", "aria-label": "Go to episode" });
    goto.addEventListener("keydown", (e) => {
      if (e.key !== "Enter") return;
      const n = parseEpisodeInput(goto.value, this.history);
      goto.classList.toggle("invalid", n === null);
      goto.title = n === null ? `Enter a number from 0 to ${this.history.outcome.length - 1}` : "";
      if (n !== null) this.load(n);
    });
    const jump = (label, n) => el("button", { class: "btn", disabled: n === null, onclick: () => this.load(n) }, label);
    const jumpsRow = el("div", { class: "row" },
      jump("First escape", jumps.firstEscape), jump("First treasure pickup", jumps.firstPickup), jump("Last episode", jumps.last), goto);

    this.filterSeg = el("span", { class: "seg" }, ...OUTCOME_FILTERS.map((f) =>
      el("button", { "data-filter": f, onclick: () => this.setFilter(f) }, OUTCOME_LABEL[f])));
    this.pager = el("span", { class: "pager" });
    this.listBody = el("tbody");
    this.listWrap = el("div", { class: "list-wrap" },
      el("table", { class: "list" },
        el("thead", {}, el("tr", {}, ...["#", "Outcome", "Return", "Steps", "ε"].map((h) => el("th", {}, h)))),
        this.listBody));
    const listSec = el("section", { class: "sec grow" },
      el("h4", {}, "Episodes"), el("div", { class: "row", style: "margin-bottom:6px" }, this.filterSeg, this.pager), this.listWrap);

    this.statsEl = el("div", { class: "stats" });
    this.qEl = el("div");
    this.guardEl = el("div", { class: "row", style: "margin-top:8px" });
    this.decisionHeading = el("h4", {}, "Q(s, ·) for the next move");
    const stateSec = el("section", { class: "sec" }, this.statsEl);
    const qSec = el("section", { class: "sec" }, this.decisionHeading, this.qEl,
      el("p", { class: "q-note" }, "Filled bar = chosen action · ★ = greedy best"), this.guardEl);

    side.append(chartSec, jumpsRow, listSec, stateSec, qSec);
    this.renderList();
  }

  setFilter(filter) {
    this.filter = filter;
    this.filtered = filterEpisodes(this.history, filter);
    this.page = this.episode === null ? 0 : pageContaining(this.filtered, this.episode) ?? 0;
    this.renderList();
  }

  renderList() {
    this.filterSeg.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.filter === this.filter));
    const pages = pageCount(this.filtered.length);
    this.page = Math.min(this.page, pages - 1);
    this.pager.replaceChildren(
      el("button", { disabled: this.page === 0, onclick: () => { this.page--; this.renderList(); }, "aria-label": "Previous page" }, "‹"),
      `page ${this.page + 1} / ${pages}`,
      el("button", { disabled: this.page >= pages - 1, onclick: () => { this.page++; this.renderList(); }, "aria-label": "Next page" }, "›"),
    );
    const h = this.history;
    const rows = pageOf(this.filtered, this.page).map((i) =>
      el("tr", { class: i === this.episode ? "sel" : "", onclick: () => this.load(i) },
        el("td", {}, fmt.int(i)),
        el("td", { class: `outcome-${h.outcome[i]}` }, h.outcome[i]),
        el("td", {}, fmt.num(h.total_reward[i])),
        el("td", {}, String(h.steps[i])),
        el("td", {}, fmt.num(h.epsilon[i], 3))));
    this.listBody.replaceChildren(...rows);
    if (rows.length === 0) {
      this.listBody.append(el("tr", {}, el("td", { colspan: 5, class: "empty-list" }, `No ${this.filter} episodes in this run.`)));
    }
    // Yerleşim oturduktan sonra kaydır (panel ilk kurulurken listenin yüksekliği henüz belli değil).
    requestAnimationFrame(() => {
      const selected = this.listWrap.querySelector("tr.sel");
      if (selected) selected.scrollIntoView({ block: "center" });
      else this.listWrap.scrollTop = 0; // Seçili bölüm bu sayfada değil: sayfanın başından göster
    });
  }

  /** Bölüm N'i sunucudan ister (yeniden simülasyon) ve oynatır. Yeni istek eskisini iptal eder. */
  async load(n) {
    this.request?.abort();
    const request = (this.request = new AbortController());
    this.episode = n;
    this.chart.setCursor(n);
    this.page = pageContaining(this.filtered, n) ?? this.page;
    this.renderList();
    // Önceki bölümün sahnesi ve paneli yeni bölüm gelene kadar gösterilmez (yanıltmasın diye).
    this.data = null;
    this.app.player.clear();
    this.app.setMaps(null);
    this.app.scene.clearFrame();
    this.app.decisionTag.hidden = true;
    this.statsEl.replaceChildren();
    this.guardEl.replaceChildren();
    this.qEl.replaceChildren(el("p", { class: "q-note" }, `Loading episode ${fmt.int(n)}…`));
    const plan = replayPlan(n, this.run.run.checkpoint_every);
    this.app.overlay(el("div", { class: "box" }, el("div", { class: "spinner" }),
      el("b", {}, `Replaying from checkpoint ${fmt.int(plan.checkpoint)}…`),
      el("span", { class: "muted" }, plan.rerun === 0
        ? `recording episode ${fmt.int(n)}`
        : `re-running ${fmt.int(plan.rerun)} episodes to reach episode ${fmt.int(n)}`)));
    try {
      this.data = await api.episode(this.run.run.id, n, request.signal);
    } catch (error) {
      if (error.name === "AbortError") return;
      this.app.overlay(null);
      this.qEl.replaceChildren(el("p", { class: "q-note" }, `Episode ${fmt.int(n)} could not be loaded. Pick another episode.`));
      this.app.showError(`Could not replay episode ${fmt.int(n)}`, error.message,
        "Episodes from other checkpoints still work. Retraining this run will recreate missing files.");
      return;
    }
    if (request !== this.request) return;
    this.app.overlay(null);
    this.showLoaded();
  }

  showLoaded() {
    if (!this.data) return;
    this.app.setMaps(this.data.maps, `as of episode ${fmt.int(this.data.episode)}`);
    this.app.player.load(this.data.frames);
  }

  /** Oynatıcı her kare değiştiğinde çağırır. */
  showFrame(k, motion = null) {
    const d = this.data;
    const frame = d.frames[k];
    const decision = decisionAt(d.frames, k, d.actions);
    this.app.scene.showFrame(frame, decision, motion, k === d.frames.length - 1 ? d.outcome : null);
    this.app.refreshHeat(frame);
    renderDecisionTag(this.app.decisionTag, decision);
    renderQPanel(this.qEl, decision, d.actions);
    renderGuard(this.guardEl, frame.guard, this.run.alarm_threshold);
    const last = k === d.frames.length - 1;
    this.decisionHeading.textContent = last ? `Episode ended: ${d.outcome}` : "Q(s, ·) for the next move";
    this.statsEl.replaceChildren(
      ...[["episode", fmt.int(d.episode)], ["step", `${k} / ${d.steps}`], ["return", fmt.num(frame.total_reward)], ["ε", fmt.num(d.epsilon, 3)]]
        .map(([label, value]) => el("div", {}, el("b", {}, value), el("span", {}, label))));
  }
}
