// Trained agent modu (kararlar 4.1–4.3, 6.5; ekran 6): seçilen ajan, seçilen seed ile keşifsiz oynar.
// Sprint 6b: "Random museum" ile hiçbir ajanın eğitimde görmediği yepyeni bir haritada da oynanabilir.

import { api } from "../api.js";
import {
  el, fmt, labelled, moreSection, renderDecisionTag, renderGuard, renderHeadline, renderQPanel, selectEl, stepLine,
} from "../hud/hud.js";
import { decisionAt } from "../logic/episode.js";
import { addOutcome, agentHeadline, nextSeed, parseSeed, randomMuseumNumber, randomSeed, sessionLine } from "../logic/play.js";

const AGENTS = [
  ["q-learning", "Q-learning"],
  ["dqn", "DQN"],
  ["shortest-path", "Shortest path"],
  ["random", "Random"],
];
const MUSEUM_SIZES = [8, 12, 16];
const AUTO_NEXT_DELAY_MS = 1200; // Sonuç görülsün diye bir sonraki bölümden önce kısa bekleme

export class TrainedAgent {
  constructor(app) {
    this.app = app;
    this.agent = "q-learning";
    this.seed = 42;
    this.museum = null; // { size, number } ya da null: seçili eğitimin kendi haritası
    this.museumSize = 12;
    this.autoNext = false; // Karar 4d.8: bölüm bitince durur; sıradaki "Next episode" ile gelir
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

  /** Panel üç katman (karar 4d.1): seçimler → büyük sonuç ve gardiyan → açılır ayrıntılar. */
  renderPanel() {
    this.agentSelect = selectEl(AGENTS, this.agent, (agent) => this.setAgent(agent), "Agent");
    this.museumSelect = selectEl([["own", "This run's map"], ...MUSEUM_SIZES.map((n) => [n, `New random museum · ${n}×${n}`])],
      "own", (value) => (value === "own" ? this.setMuseum(null) : this.newMuseum(Number(value))), "Museum");
    this.museumNote = el("p", { class: "q-note" });
    const picks = el("section", { class: "sec" },
      labelled("Agent", this.agentSelect), labelled("Museum", this.museumSelect), this.museumNote);

    this.headlineEl = el("div");
    this.sessionEl = el("p", { class: "q-note" });
    this.guardEl = el("div");
    const result = el("section", { class: "sec headline" }, this.headlineEl, this.sessionEl, this.guardEl);

    this.stepEl = el("div");
    this.qEl = el("div");
    this.qNote = el("p", { class: "q-note" }, "Filled bar = chosen move · ★ = best move");
    const thinking = moreSection("What the agent thinks", { open: true }, this.stepEl, this.qEl, this.qNote);

    this.seedInput = el("input", { class: "input", "aria-label": "Seed", style: "width:100px" });
    this.seedInput.addEventListener("keydown", (e) => e.key === "Enter" && this.replayInput());
    const auto = el("input", { type: "checkbox", id: "auto-next", checked: this.autoNext });
    auto.addEventListener("change", () => (this.autoNext = auto.checked));
    const settings = moreSection("Seed and playback", {},
      el("div", { class: "row" }, this.seedInput,
        el("button", { class: "btn", onclick: () => this.replayInput() }, "Replay"),
        el("button", { class: "btn", onclick: () => this.load(randomSeed()) }, "Random")),
      el("p", { class: "q-note" }, "Same seed = same starting state, so agents can be compared. Later steps can differ."),
      el("label", { class: "check", for: "auto-next" }, auto, "Play the next episode automatically"));

    this.nextButton = el("button", { class: "btn primary block", onclick: () => this.next() });
    this.app.side.replaceChildren(picks, result, thinking, settings, el("div", { class: "bottom" }, this.nextButton));
    this.seedInput.value = String(this.seed);
    this.syncMuseum();
  }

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
    this.museumSelect.value = this.museum ? String(this.museum.size) : "own";
    const qTableNote = this.agent === "q-learning" ? ` This Q-table only knows ${this.run?.run.level}; every cell here is new to it.` : "";
    this.museumNote.textContent = this.museum
      ? `Museum #${fmt.int(this.museum.number)} was generated just now; no agent has trained on it.${qTableNote}`
      : "";
    this.museumNote.hidden = !this.museum;
    this.nextButton.textContent = this.museum ? "New museum" : "Next episode";
  }

  /** Sıradaki: eğitimin haritasında yeni seed, müzede yepyeni bir müze. */
  next() {
    if (this.museum) this.newMuseum(this.museumSize);
    else this.load(nextSeed(this.seed));
  }

  /** Ajan değişince aynı seed yeniden oynatılır: ajanlar aynı başlangıçla karşılaştırılır (karar 4.3). */
  setAgent(agent) {
    this.agent = agent;
    this.syncMuseum();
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
    const tally = this.tallies[this.agent] ?? {};
    renderHeadline(this.headlineEl, agentHeadline({
      agent: this.agent, evaluation: this.evaluation, dqn: this.dqn, museum: this.museum, tally, runId: this.run.run.id,
    }));
    // Yeni müzede büyük sonuç zaten bu oturumun oranı: aynı bilgi ikinci kez yazılmaz.
    this.sessionEl.textContent = this.museum ? "" : sessionLine(tally);
    this.sessionEl.hidden = !this.sessionEl.textContent;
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
      this.stepEl.replaceChildren();
      this.qEl.replaceChildren(el("p", { class: "q-note" }, `Seed ${seed} could not be played. Try another seed.`));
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
    this.stepEl.replaceChildren(stepLine([
      last ? `ended: ${d.outcome}` : `step ${k} / ${d.steps}`, `return ${fmt.num(frame.total_reward)}`, `seed ${fmt.int(d.seed)}`,
    ]));
    this.qNote.hidden = !hasQ || last;
    if (hasQ) {
      renderQPanel(this.qEl, decision, d.actions);
    } else {
      // Karar 6.5: Q-değeri olmayan ajanlarda panel bunu açıkça söyler.
      const next = d.frames[k + 1];
      this.qEl.replaceChildren(el("p", { class: "q-note" },
        `This agent has no Q-values.${next ? ` It moves ${next.action}.` : ""}`));
    }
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
