// Episode viewer (kararlar 3.1–3.6, ekranlar 4, 5, 8d).

import { api } from "../api.js";
import { outcomeChart } from "../hud/chart.js";
import { el, fmt, moreSection, renderDecisionTag, renderGuard, renderQPanel, selectEl, stepLine } from "../hud/hud.js";
import { decisionAt } from "../logic/episode.js";
import { StageComparison } from "./compare.js";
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
    this.comparing = false; // Sprint 4e: "Compare stages" görünümü açık mı
    this.compare = new StageComparison(app, { onExit: () => this.stopCompare() });
  }

  /** Seçili eğitim değişince (ya da sekmeye girilince) paneli kurar. */
  async open(run, history) {
    this.run = run;
    this.history = history;
    this.filtered = filterEpisodes(history, this.filter);
    if (this.comparing) return this.compare.open(run); // Eğitim değişti: karşılaştırma yeni eğitimle sürer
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
    if (this.comparing) {
      this.comparing = false;
      this.compare.close();
    }
  }

  /** Kararlar 4e.1–4e.6: eğitimin dört anı yan yana. Bölüm isteği iptal edilir, sahne paneli gizlenir. */
  async startCompare() {
    this.request?.abort();
    this.comparing = true;
    this.app.overlay(null);
    this.app.setMaps(null);
    this.app.decisionTag.hidden = true;
    await this.compare.open(this.run);
  }

  stopCompare() {
    this.comparing = false;
    this.compare.close();
    this.renderPanel();
    if (this.data) this.showLoaded();
    else if (this.episode !== null) this.load(this.episode);
  }

  renderPanel() {
    const side = this.app.side;
    side.replaceChildren();
    const jumps = quickJumps(this.history);

    this.chart = outcomeChart(this.history, (n) => this.load(n));
    const compareButton = el("button", { class: "btn block", onclick: () => this.startCompare(),
      title: "Four moments of this run side by side, same episode, no exploration" }, "Compare training stages");
    const chartSec = el("section", { class: "sec" },
      el("h4", {}, "Outcomes over the run"), ...this.chart.nodes, compareButton);

    // Hızlı atlama ve "bölüme git" tek satırda (karar 4d.3: 3+ seçenek açılır liste).
    const jumpOptions = [["", "Jump to…"],
      ...[["firstEscape", "First escape"], ["firstPickup", "First treasure pickup"], ["last", "Last episode"]]
        .filter(([key]) => jumps[key] !== null)];
    const jumpSelect = selectEl(jumpOptions, "", (key) => {
      jumpSelect.value = "";
      if (key) this.load(jumps[key]);
    }, "Jump to an episode");
    jumpSelect.classList.remove("wide");
    jumpSelect.style.width = "104px";
    const goto = el("input", { class: "input", placeholder: "Episode #", "aria-label": "Go to episode", style: "width:0;flex:1;min-width:70px" });
    goto.addEventListener("keydown", (e) => {
      if (e.key !== "Enter") return;
      const n = parseEpisodeInput(goto.value, this.history);
      goto.classList.toggle("invalid", n === null);
      goto.title = n === null ? `Enter a number from 0 to ${this.history.outcome.length - 1}` : "";
      if (n !== null) this.load(n);
    });

    this.filterSelect = selectEl(OUTCOME_FILTERS.map((f) => [f, OUTCOME_LABEL[f]]), this.filter, (f) => this.setFilter(f), "Show episodes");
    this.filterSelect.classList.remove("wide");
    this.pager = el("span", { class: "pager" });
    this.listBody = el("tbody");
    this.listWrap = el("div", { class: "list-wrap" },
      el("table", { class: "list" },
        el("thead", {}, el("tr", {}, ...["#", "Outcome", "Return", "Steps", "ε"].map((h) => el("th", {}, h)))),
        this.listBody));
    // Liste sıkışmasın diye süzgeç, atlama ve "bölüme git" tek satırda; sayfa düğmeleri başlıkta.
    const listSec = el("section", { class: "sec grow" },
      el("h4", {}, "Episodes", this.pager), el("div", { class: "row nowrap" }, this.filterSelect, jumpSelect, goto), this.listWrap);

    this.stepEl = el("div");
    this.guardEl = el("div");
    this.qEl = el("div");
    const thinking = moreSection("What the agent thinks", { open: true }, this.stepEl, this.guardEl, this.qEl);

    side.append(chartSec, listSec, thinking);
    this.renderList();
  }

  setFilter(filter) {
    this.filter = filter;
    this.filtered = filterEpisodes(this.history, filter);
    this.page = this.episode === null ? 0 : pageContaining(this.filtered, this.episode) ?? 0;
    this.renderList();
  }

  renderList() {
    this.filterSelect.value = this.filter;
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
    this.stepEl.replaceChildren();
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
    if (this.comparing) return this.compare.showFrame(k, motion);
    const d = this.data;
    const frame = d.frames[k];
    const decision = decisionAt(d.frames, k, d.actions);
    this.app.scene.showFrame(frame, decision, motion, k === d.frames.length - 1 ? d.outcome : null);
    this.app.refreshHeat(frame);
    renderDecisionTag(this.app.decisionTag, decision);
    renderQPanel(this.qEl, decision, d.actions);
    renderGuard(this.guardEl, frame.guard, this.run.alarm_threshold);
    const last = k === d.frames.length - 1;
    this.stepEl.replaceChildren(stepLine([
      `episode ${fmt.int(d.episode)}`, last ? `ended: ${d.outcome}` : `step ${k} / ${d.steps}`,
      `return ${fmt.num(frame.total_reward)}`, `ε ${fmt.num(d.epsilon, 3)}`,
    ]));
  }
}
