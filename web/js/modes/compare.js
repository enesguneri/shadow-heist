// Compare stages (Sprint 4e, kararlar 4e.1–4e.6): Episodes içinde, eğitimin dört anındaki ajan yan yana oynar.
// Dördü de aynı bölüm seed'iyle ve keşif kapalıyken başlar; aradaki fark yalnızca ajanın ne kadar öğrendiğidir.
// Oynat/duraklat, adım ve hız alttaki ortak oynatma çubuğundadır.

import { api } from "../api.js";
import { el, fmt } from "../hud/hud.js";
import { frameAt, longestFrames, playStatus, stageRates, stageTitle } from "../logic/compare.js";
import { parseSeed, randomSeed } from "../logic/play.js";
import { Scene } from "../scene/scene.js";

const MAX_STAGES = 4;

export class StageComparison {
  constructor(app, { onExit }) {
    this.app = app;
    this.root = document.querySelector("#compare");
    this.seed = randomSeed();
    this.request = null;
    this.plays = [];
    this.build(onExit);
  }

  build(onExit) {
    this.titleEl = el("span", { class: "compare-title" });
    this.seedInput = el("input", { class: "input mono", "aria-label": "Episode seed", style: "width:96px" });
    this.seedInput.addEventListener("keydown", (e) => {
      if (e.key !== "Enter") return;
      const seed = parseSeed(this.seedInput.value);
      this.seedInput.classList.toggle("invalid", seed === null);
      this.seedInput.title = seed === null ? "Enter a whole number from 0 to 2,147,483,647" : "";
      if (seed !== null) this.load(seed);
    });
    const bar = el("div", { class: "compare-bar" },
      el("button", { class: "btn", onclick: onExit }, "‹ Back to episodes"),
      this.titleEl,
      el("label", { class: "compare-seed" }, el("span", { class: "muted" }, "Seed"), this.seedInput),
      el("button", { class: "btn primary", onclick: () => this.load(randomSeed()) }, "Next episode"));
    this.grid = el("div", { class: "compare-grid" });
    this.cells = Array.from({ length: MAX_STAGES }, () => {
      const view = el("div", { class: "compare-view" });
      const title = el("b");
      const rates = el("span", { class: "muted" });
      const status = el("span", { class: "compare-status" });
      const cell = el("figure", { class: "compare-cell" }, view, el("figcaption", {}, title, rates, status));
      this.grid.append(cell);
      return { cell, view, title, rates, status, scene: null, shownIndex: null };
    });
    this.root.replaceChildren(bar, this.grid);
  }

  /** Sahneler ilk açılışta bir kez kurulur ve yeniden kullanılır (her açılışta yeni WebGL bağlamı açılmasın). */
  scenes() {
    for (const cell of this.cells) cell.scene ??= new Scene(cell.view, { bottomRoom: 0.3 });
    return this.cells.map((c) => c.scene);
  }

  async open(run) {
    this.run = run;
    document.body.classList.add("comparing");
    this.root.hidden = false;
    this.app.scene.setActive(false); // Arkadaki tek sahne görünmezken çizilmesin
    for (const scene of this.scenes()) {
      scene.setActive(true);
      if (scene.map?.name !== run.map.name) scene.setMap(run.map);
    }
    this.titleEl.textContent = `How the agent learned · ${run.run.level} · seed ${run.run.seed}`;
    this.cells.forEach((c) => {
      c.title.textContent = "Loading…";
      c.rates.textContent = c.status.textContent = "";
    });
    let stages;
    try {
      stages = await this.app.cached(`stages:${run.run.id}`, () => api.stages(run.run.id));
    } catch (error) {
      this.cells.forEach((c) => (c.title.textContent = "Could not load"));
      return this.app.showError("Could not compare the stages", error.message,
        "The checkpoints of this run may be missing. Retraining the run recreates them.");
    }
    if (this.run !== run) return;
    this.stages = stages.stages.slice(0, MAX_STAGES);
    this.grid.dataset.count = String(this.stages.length);
    this.cells.forEach((c, i) => {
      const stage = this.stages[i];
      c.cell.hidden = !stage;
      if (!stage) return;
      c.title.textContent = stageTitle(stage);
      c.rates.textContent = stageRates(stage, stages.episodes);
    });
    await this.load(this.seed);
  }

  close() {
    this.request?.abort();
    this.request = null;
    this.root.hidden = true;
    document.body.classList.remove("comparing");
    for (const cell of this.cells) cell.scene?.setActive(false);
    this.app.scene.setActive(true);
    this.app.player.clear();
  }

  /** Dört aşamayı aynı seed'le ister (karar 4e.5). Yeni istek eskisini iptal eder. */
  async load(seed) {
    if (!this.stages) return;
    this.request?.abort();
    const request = (this.request = new AbortController());
    this.seed = seed;
    this.seedInput.value = String(seed);
    this.seedInput.classList.remove("invalid");
    this.plays = [];
    this.app.player.clear();
    this.cells.forEach((c) => {
      c.scene?.clearFrame();
      c.shownIndex = null;
      c.status.textContent = "Loading…";
      c.status.className = "compare-status";
    });
    let plays;
    try {
      plays = await Promise.all(this.stages.map((s) => api.playStage(this.run.run.id, s.episode, seed, request.signal)));
    } catch (error) {
      if (error.name === "AbortError") return;
      this.cells.forEach((c) => (c.status.textContent = ""));
      return this.app.showError(`Could not play seed ${fmt.int(seed)}`, error.message, "Try another seed.");
    }
    if (request !== this.request) return;
    this.plays = plays;
    this.app.player.load(longestFrames(plays), { markers: false });
  }

  /** Ortak oynatıcı her adımda çağırır. Bölümü biten aşama son karesinde bekler. */
  showFrame(k, motion = null) {
    this.plays.forEach((play, i) => {
      const cell = this.cells[i];
      const { index, done } = frameAt(play.frames, k);
      cell.status.textContent = playStatus(play, k);
      cell.status.className = `compare-status${done ? ` outcome-${play.outcome}` : ""}`;
      // Bitmiş aşamaya her adımda aynı kareyi yeniden vermek, bitiş efektini baştan başlatırdı.
      if (motion && index === cell.shownIndex) return;
      cell.shownIndex = index;
      cell.scene.showFrame(play.frames[index], null, index === k ? motion : null, done ? play.outcome : null);
    });
  }

  setTheme() {
    for (const cell of this.cells) cell.scene?.setTheme();
  }
}
