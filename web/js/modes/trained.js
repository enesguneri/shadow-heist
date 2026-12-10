// Trained agent modu (kararlar 4.1–4.3, 6.5; ekran 6): seçilen ajan, seçilen seed ile keşifsiz oynar.

import { api } from "../api.js";
import { el, fmt, renderDecisionTag, renderGuard, renderQPanel } from "../hud/hud.js";
import { decisionAt } from "../logic/episode.js";
import { addOutcome, evaluationRate, nextSeed, parseSeed, randomSeed } from "../logic/play.js";

const AGENTS = [
  ["q-learning", "Q-learning"],
  ["shortest-path", "Shortest path"],
  ["random", "Random"],
];
const AGENT_LABEL = Object.fromEntries(AGENTS);
const AUTO_NEXT_DELAY_MS = 1200; // Sonuç görülsün diye bir sonraki bölümden önce kısa bekleme

export class TrainedAgent {
  constructor(app) {
    this.app = app;
    this.agent = "q-learning";
    this.seed = 42;
    this.autoNext = true;
    this.runChanged();
  }

  /** Seçili eğitim değişince sayaçlar sıfırlanır (her eğitimin kendi oturumu). */
  runChanged() {
    this.tallies = {}; // ajan → { escaped, detected, caught, timeout }
    this.counted = new Set(); // "ajan:seed": aynı bölüm iki kez sayılmasın
    this.data = null;
  }

  async open(run) {
    this.run = run;
    this.renderPanel();
    this.app.player.onEnd = () => this.onEnd();
    const id = run.run.id;
    const [maps, evaluation] = await Promise.all([this.app.finalMaps(id), this.app.evaluation(id)]);
    if (this.run !== run) return; // Bu sırada başka eğitim seçildi
    this.evaluation = evaluation;
    this.renderTally();
    this.app.setMaps(maps, "final Q-table");
    await this.load(this.seed);
  }

  close() {
    this.request?.abort();
    clearTimeout(this.timer);
  }

  renderPanel() {
    this.agentSeg = el("span", { class: "seg" }, ...AGENTS.map(([key, label]) =>
      el("button", { "data-agent": key, onclick: () => this.setAgent(key) }, label)));
    const agentSec = el("section", { class: "sec" }, el("h4", {}, "Agent"), this.agentSeg);

    this.seedInput = el("input", { class: "input", "aria-label": "Seed", style: "width:110px" });
    this.seedInput.addEventListener("keydown", (e) => e.key === "Enter" && this.replayInput());
    const scenarioSec = el("section", { class: "sec" }, el("h4", {}, "Scenario"),
      el("div", { class: "row" },
        el("span", { class: "muted" }, "Seed"), this.seedInput,
        el("button", { class: "btn", onclick: () => this.replayInput() }, "Replay this seed"),
        el("button", { class: "btn", onclick: () => this.load(randomSeed()) }, "Random seed")),
      el("p", { class: "q-note" }, "Same seed = same starting state. Later steps can differ between agents."));

    this.tallyHeading = el("h4");
    this.tallyEl = el("div", { class: "stats" });
    this.evalEl = el("p", { class: "q-note" });
    const tallySec = el("section", { class: "sec" }, this.tallyHeading, this.tallyEl, this.evalEl);

    this.statsEl = el("div", { class: "stats" });
    this.decisionHeading = el("h4", {}, "Q(s, ·) for the next move");
    this.qEl = el("div");
    this.qNote = el("p", { class: "q-note" }, "Filled bar = chosen action · ★ = greedy best");
    this.guardEl = el("div", { class: "row", style: "margin-top:8px" });
    const stateSec = el("section", { class: "sec" }, this.statsEl);
    const qSec = el("section", { class: "sec" }, this.decisionHeading, this.qEl, this.qNote, this.guardEl);

    const auto = el("input", { type: "checkbox", id: "auto-next", checked: this.autoNext });
    auto.addEventListener("change", () => (this.autoNext = auto.checked));
    const nextRow = el("div", { class: "row" },
      el("button", { class: "btn primary", onclick: () => this.load(nextSeed(this.seed)) }, "Next episode"),
      el("label", { class: "check", for: "auto-next" }, auto, "auto-play next"));

    this.app.side.replaceChildren(agentSec, scenarioSec, tallySec, stateSec, qSec, nextRow);
    this.seedInput.value = String(this.seed);
    this.syncAgentSeg();
  }

  syncAgentSeg() {
    this.agentSeg.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.agent === this.agent));
  }

  /** Ajan değişince aynı seed yeniden oynatılır: ajanlar aynı başlangıçla karşılaştırılır (karar 4.3). */
  setAgent(agent) {
    this.agent = agent;
    this.syncAgentSeg();
    this.renderTally();
    this.load(this.seed);
  }

  replayInput() {
    const seed = parseSeed(this.seedInput.value);
    this.seedInput.classList.toggle("invalid", seed === null);
    this.seedInput.title = seed === null ? "Enter a whole number from 0 to 2,147,483,647" : "";
    if (seed !== null) this.load(seed);
  }

  renderTally() {
    const t = this.tallies[this.agent] ?? {};
    this.tallyHeading.textContent = `This session · ${AGENT_LABEL[this.agent]}`;
    this.tallyEl.replaceChildren(
      ...[["escaped", t.escaped ?? 0], ["detected", t.detected ?? 0], ["caught / timeout", (t.caught ?? 0) + (t.timeout ?? 0)]]
        .map(([label, value]) => el("div", {}, el("b", {}, String(value)), el("span", {}, label))));
    const rate = evaluationRate(this.evaluation, this.agent);
    this.evalEl.textContent = rate
      ? `Evaluation for this run: ${rate} escape over ${fmt.int(this.evaluation.reports[0].episodes)} greedy episodes.`
      : `No saved evaluation for this run. Create it with: python -m shadow_heist.cli.evaluate --run ${this.run.run.id}`;
  }

  async load(seed) {
    clearTimeout(this.timer);
    this.request?.abort();
    const request = (this.request = new AbortController());
    this.seed = seed;
    this.seedInput.value = String(seed);
    this.seedInput.classList.remove("invalid");
    let data;
    try {
      data = await api.play(this.run.run.id, this.agent, seed, request.signal);
    } catch (error) {
      if (error.name === "AbortError") return;
      this.data = null;
      this.app.player.clear();
      this.app.scene.clearFrame();
      this.app.decisionTag.hidden = true;
      this.qEl.replaceChildren(el("p", { class: "q-note" }, `Seed ${seed} could not be played.`));
      this.app.showError(`Could not play seed ${fmt.int(seed)}`, error.message);
      return;
    }
    if (request !== this.request) return;
    this.data = data;
    this.app.player.load(data.frames);
  }

  /** Bölüm sonuna kendiliğinden gelindi: "auto-play next" açıksa kısa bir beklemeden sonra sıradaki seed. */
  onEnd() {
    if (!this.autoNext) return;
    this.timer = setTimeout(() => this.load(nextSeed(this.seed)), AUTO_NEXT_DELAY_MS);
  }

  /** Oynatıcı her kare değiştiğinde çağırır. */
  showFrame(k, motion = null) {
    const d = this.data;
    if (!d) return;
    const frame = d.frames[k];
    const hasQ = d.agent === "q-learning";
    const decision = hasQ ? decisionAt(d.frames, k, d.actions) : null;
    this.app.scene.showFrame(frame, decision, motion, k === d.frames.length - 1 ? d.outcome : null);
    this.app.refreshHeat(frame);
    renderDecisionTag(this.app.decisionTag, decision);
    renderGuard(this.guardEl, frame.guard, this.run.alarm_threshold);

    const last = k === d.frames.length - 1;
    if (last) this.count(d);
    this.decisionHeading.textContent = last ? `Episode ended: ${d.outcome}` : hasQ ? "Q(s, ·) for the next move" : "Next move";
    this.qNote.hidden = !hasQ;
    if (hasQ) {
      renderQPanel(this.qEl, decision, d.actions);
    } else {
      // Karar 6.5: Q-değeri olmayan ajanlarda panel bunu açıkça söyler.
      const next = d.frames[k + 1];
      this.qEl.replaceChildren(el("p", { class: "q-note" },
        `This agent has no Q-values.${next ? ` It moves ${next.action}.` : ""}`));
    }
    this.statsEl.replaceChildren(
      ...[["seed", fmt.int(d.seed)], ["step", `${k} / ${d.steps}`], ["return", fmt.num(frame.total_reward)], ["ε", "0 (greedy)"]]
        .map(([label, value]) => el("div", {}, el("b", {}, value), el("span", {}, label))));
  }

  /** Bölüm sonu ilk kez gösterildiğinde sayaca eklenir (aynı ajan + seed bir kez sayılır). */
  count(d) {
    const key = `${d.agent}:${d.seed}`;
    if (this.counted.has(key)) return;
    this.counted.add(key);
    this.tallies[d.agent] = addOutcome(this.tallies[d.agent] ?? {}, d.outcome);
    if (d.agent === this.agent) this.renderTally();
  }
}
