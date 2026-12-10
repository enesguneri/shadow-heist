// Trained agent modu (kararlar 4.1–4.3, 6.5; ekran 6): seçilen ajan, seçilen seed ile keşifsiz oynar.
// Sprint 6b: "Random museum" ile hiçbir ajanın eğitimde görmediği yepyeni bir haritada da oynanabilir.

import { api } from "../api.js";
import { el, fmt, renderDecisionTag, renderGuard, renderQPanel } from "../hud/hud.js";
import { decisionAt } from "../logic/episode.js";
import { addOutcome, evaluationRate, nextSeed, parseSeed, randomMuseumNumber, randomSeed } from "../logic/play.js";

const AGENTS = [
  ["q-learning", "Q-learning"],
  ["dqn", "DQN"],
  ["shortest-path", "Shortest path"],
  ["random", "Random"],
];
const MUSEUM_SIZES = [8, 12, 16];
const AGENT_LABEL = Object.fromEntries(AGENTS);
const AUTO_NEXT_DELAY_MS = 1200; // Sonuç görülsün diye bir sonraki bölümden önce kısa bekleme

export class TrainedAgent {
  constructor(app) {
    this.app = app;
    this.agent = "q-learning";
    this.seed = 42;
    this.museum = null; // { size, number } ya da null: seçili eğitimin kendi haritası
    this.museumSize = 12;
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
    this.museum = null; // Sekmeye her girişte eğitimin kendi haritasından başlanır
    this.renderPanel();
    this.app.player.onEnd = () => this.onEnd();
    const id = run.run.id;
    const [maps, evaluation, dqn] = await Promise.all([this.app.finalMaps(id), this.app.evaluation(id), this.app.dqnInfo()]);
    if (this.run !== run) return; // Bu sırada başka eğitim seçildi
    this.maps = maps;
    this.evaluation = evaluation;
    this.dqn = dqn;
    this.renderTally();
    this.showMap();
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
    this.museumSeg = el("span", { class: "seg" },
      el("button", { "data-museum": "own", onclick: () => this.setMuseum(null) }, "This run's map"),
      ...MUSEUM_SIZES.map((size) => el("button", { "data-museum": String(size), onclick: () => this.newMuseum(size) }, `Random ${size}×${size}`)));
    this.museumNote = el("p", { class: "q-note" });
    const museumSec = el("section", { class: "sec" }, el("h4", {}, "Museum"), this.museumSeg, this.museumNote);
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
      (this.nextButton = el("button", { class: "btn primary", onclick: () => this.next() })),
      el("label", { class: "check", for: "auto-next" }, auto, "auto-play next"));

    this.app.side.replaceChildren(agentSec, museumSec, scenarioSec, tallySec, stateSec, qSec, nextRow);
    this.seedInput.value = String(this.seed);
    this.syncAgentSeg();
    this.syncMuseum();
  }

  // ---------------------------------------------------------------- müze (Sprint 6b)
  newMuseum(size) {
    this.museumSize = size;
    this.setMuseum({ size, number: randomMuseumNumber() });
  }

  setMuseum(museum) {
    if ((museum === null) !== (this.museum === null)) {
      this.tallies = {}; // Eğitimin haritası ile yeni müzelerin sonuçları karışmasın
      this.counted.clear();
    }
    this.museum = museum;
    this.syncMuseum();
    this.renderTally();
    if (museum === null) this.showMap();
    this.load(this.seed);
  }

  /** Seçili eğitimin kendi haritası ve Q-tablosunun ısı haritası. */
  showMap() {
    if (this.app.scene.map?.name !== this.run.map.name) this.app.scene.setMap(this.run.map);
    this.app.setMaps(this.maps, "final Q-table");
  }

  syncMuseum() {
    const active = this.museum ? String(this.museum.size) : "own";
    this.museumSeg.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.museum === active));
    this.museumNote.textContent = this.museum
      ? `Museum #${fmt.int(this.museum.number)} was generated just now; no agent has trained on it. Switch agents to compare them here.`
      : "Press a size to generate a museum that no agent has seen before.";
    this.nextButton.textContent = this.museum ? "New museum" : "Next episode";
  }

  /** Sıradaki: eğitimin haritasında yeni seed, müzede yepyeni bir müze. */
  next() {
    if (this.museum) this.newMuseum(this.museumSize);
    else this.load(nextSeed(this.seed));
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
    this.evalEl.textContent = this.evaluationText();
  }

  evaluationText() {
    if (this.agent === "dqn") {
      return this.dqn
        ? `On ${this.dqn.maps} museums it never saw in training (12×12): ${Math.round(this.dqn.unseen_success * 100)}% escape over ${fmt.int(this.dqn.episodes)} episodes.`
        : "The DQN agent has not been trained yet: python -m shadow_heist.cli.experiments run generalization";
    }
    if (this.museum) return this.agent === "q-learning" ? `This Q-table only knows ${this.run.run.level}; every cell here is new to it.` : "";
    const rate = evaluationRate(this.evaluation, this.agent);
    return rate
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
      data = await api.play(this.run.run.id, this.agent, seed, this.museum, request.signal);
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
    if (data.map && this.app.scene.map?.name !== data.map.name) {
      this.app.setMaps(null); // Isı haritası eğitimin haritasına aittir
      this.app.scene.setMap(data.map);
    }
    this.data = data;
    this.app.player.load(data.frames);
  }

  /** Bölüm sonuna kendiliğinden gelindi: "auto-play next" açıksa kısa bir beklemeden sonra sıradaki seed. */
  onEnd() {
    if (!this.autoNext) return;
    this.timer = setTimeout(() => this.next(), AUTO_NEXT_DELAY_MS);
  }

  /** Oynatıcı her kare değiştiğinde çağırır. */
  showFrame(k, motion = null) {
    const d = this.data;
    if (!d) return;
    const frame = d.frames[k];
    const hasQ = d.agent === "q-learning" || d.agent === "dqn";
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
    const key = `${d.agent}:${d.seed}:${d.museum?.number ?? "own"}`;
    if (this.counted.has(key)) return;
    this.counted.add(key);
    this.tallies[d.agent] = addOutcome(this.tallies[d.agent] ?? {}, d.outcome);
    if (d.agent === this.agent) this.renderTally();
  }
}
