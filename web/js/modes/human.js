// Human modu (kararlar 4.4–4.6, 6.3; ekran 7): hırsızı klavyeyle oynamak.
// Oyun sunucuda yaşar; tarayıcı yalnızca basılan eylemi gönderir ve dönen kareyi çizer.

import { api } from "../api.js";
import { el, fmt, renderGuard, renderQPanel } from "../hud/hud.js";
import { bestActions } from "../logic/episode.js";
import { addOutcome, evaluationRate, keyToAction, nextSeed, rateText, resultSummary, tallyTotal } from "../logic/play.js";

const SLIP_TAG_MS = 1200;
const HUMAN_STEP_MS = 200; // Bir hamlenin kayma süresi bunun %80'i (160 ms)

export class HumanMode {
  constructor(app) {
    this.app = app;
    this.seed = 42;
    this.adviceOn = false; // Karar 4.5: varsayılan kapalı
    this.runChanged();

    this.modal = document.querySelector("#result-modal");
    document.querySelector("#result-close").addEventListener("click", () => this.closeResult());
    document.querySelector("#result-again").addEventListener("click", () => this.playAgain());
    document.addEventListener("keydown", (e) => {
      if (this.modal.hidden) return;
      if (e.key === "Escape") this.closeResult();
      if (e.key === "Enter") {
        e.preventDefault();
        this.playAgain();
      }
    });
  }

  runChanged() {
    this.tally = {};
    this.game = null; // { id, runId }
    this.view = null; // Sunucunun son cevabı (HumanView)
    this.frames = [];
  }

  async open(run) {
    this.run = run;
    this.renderPanel();
    const id = run.run.id;
    const [maps, evaluation] = await Promise.all([this.app.finalMaps(id), this.app.evaluation(id)]);
    if (this.run !== run) return;
    this.evaluation = evaluation;
    this.app.setMaps(maps, "final Q-table");
    this.renderScore();
    if (this.game?.runId === id) this.render(); // Sekmeye geri dönüldü: oyun kaldığı yerden sürer
    else await this.start(this.seed);
  }

  close() {
    clearTimeout(this.slipTimer);
    this.modal.hidden = true;
  }

  renderPanel() {
    const controls = el("section", { class: "sec" }, el("h4", {}, "Controls"),
      el("div", { class: "row" }, el("kbd", {}, "↑ ↓ ← →"), "or", el("kbd", {}, "W A S D"), "move ·", el("kbd", {}, "Space"), "wait"),
      el("p", { class: "q-note" }, "One key = one step. Same rules as the agent, including a 5% chance to slip sideways."));

    this.statusHeading = el("h4");
    this.statsEl = el("div", { class: "stats" });
    this.guardEl = el("div", { class: "row", style: "margin-top:8px" });
    const status = el("section", { class: "sec" }, this.statusHeading, this.statsEl, this.guardEl);

    this.adviceSeg = el("span", { class: "seg" },
      el("button", { "data-advice": "off", onclick: () => this.setAdvice(false) }, "Off"),
      el("button", { "data-advice": "on", onclick: () => this.setAdvice(true) }, "On"));
    this.adviceEl = el("div");
    const advice = el("section", { class: "sec" }, el("h4", {}, "Show agent's advice", this.adviceSeg), this.adviceEl);

    this.scoreEl = el("div", { class: "stats" });
    const score = el("section", { class: "sec" }, el("h4", {}, "You vs agent"), this.scoreEl);

    const buttons = el("div", { class: "row" },
      el("button", { class: "btn", onclick: () => this.start(this.seed), title: "Same seed, same starting state" }, "Restart"),
      el("button", { class: "btn", onclick: () => this.start(nextSeed(this.seed)) }, "New seed"));

    this.app.side.replaceChildren(controls, status, advice, score, buttons);
    this.syncAdviceSeg();
  }

  setAdvice(on) {
    this.adviceOn = on;
    this.syncAdviceSeg();
    this.renderAdvice();
  }

  syncAdviceSeg() {
    this.adviceSeg.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", (b.dataset.advice === "on") === this.adviceOn));
  }

  async start(seed) {
    this.closeResult();
    this.seed = seed;
    let view;
    try {
      view = await api.humanNew(this.run.run.id, seed);
    } catch (error) {
      this.app.showError("Could not start a new game", error.message);
      return;
    }
    this.game = { id: view.id, runId: this.run.run.id };
    this.view = view;
    this.frames = [view.frame];
    this.render();
  }

  /** main.js, Human sekmesindeyken basılan her tuşu buraya iletir. */
  async onKey(e) {
    const action = keyToAction(e.key);
    if (!action) return;
    e.preventDefault();
    // Panelde odakta kalan bir düğme Space ile ayrıca tıklanmasın.
    if (e.target instanceof HTMLButtonElement) e.target.blur();
    if (this.busy || !this.game || this.view.done) return; // Sıra tabanlı: önceki hamlenin cevabı beklenir
    this.busy = true;
    try {
      const view = await api.humanStep(this.game.id, action);
      this.view = view;
      this.frames.push(view.frame);
      this.render({ stepMs: HUMAN_STEP_MS });
      if (view.frame.slipped) this.flashSlip();
      if (view.done) this.finish();
    } catch (error) {
      const lost = error.status === 404;
      this.app.showError(lost ? "This game was lost" : "Could not make that move", error.message,
        lost ? "The server keeps only recent games in memory (and forgets them when it restarts). Press Restart." : "");
    } finally {
      this.busy = false;
    }
  }

  /** `motion`: bir hamlenin sonucuysa karakterler kayarak gider; yeni oyunda ve sekmeye dönüşte anında. */
  render(motion = null) {
    const frame = this.view.frame;
    this.app.scene.showFrame(frame, null, motion, this.view.done ? this.view.outcome : null);
    this.app.refreshHeat(frame);
    this.app.decisionTag.hidden = true;
    this.statusHeading.textContent = this.view.done ? `Game over: ${this.view.outcome}` : "Your turn";
    this.statsEl.replaceChildren(
      ...[["seed", fmt.int(this.view.seed)], ["step", String(frame.step)], ["return", fmt.num(frame.total_reward)],
        ["treasure", frame.has_item ? "carrying" : "not yet"]]
        .map(([label, value]) => el("div", {}, el("b", {}, value), el("span", {}, label))));
    renderGuard(this.guardEl, frame.guard, this.run.alarm_threshold);
    this.renderAdvice();
  }

  /** Karar 4.5: eğitilmiş ajanın bu durumdaki Q-değerleri ve seçeceği hamle. */
  renderAdvice() {
    if (!this.view) return;
    if (!this.adviceOn) {
      this.adviceEl.replaceChildren(el("p", { class: "q-note" }, "Turn it on to see what the trained agent would do here."));
      return;
    }
    const advice = this.view.advice;
    if (!advice) {
      this.adviceEl.replaceChildren(el("p", { class: "q-note" }, "The game is over: there is no next move."));
      return;
    }
    const decision = { qValues: advice.q_values, chosen: -1, best: bestActions(advice.q_values), explored: false };
    const panel = el("div");
    renderQPanel(panel, decision, advice.actions);
    const text = !advice.known
      ? "The agent never saw this state in training, so every value is 0: it has no advice here."
      : advice.best.length === 1
        ? ["Agent would move ", el("b", {}, advice.best[0])]
        : ["Agent rates these equally: ", el("b", {}, advice.best.join(", "))];
    this.adviceEl.replaceChildren(panel, el("p", { class: "advice-line" }, ...[text].flat()));
  }

  renderScore() {
    const escaped = this.tally.escaped ?? 0;
    const total = tallyTotal(this.tally);
    const agentRate = evaluationRate(this.evaluation, "q-learning") ?? "–";
    this.scoreEl.replaceChildren(
      ...[["you escaped", `${escaped} / ${total}`], ["your rate", rateText(escaped, total)], ["agent", agentRate]]
        .map(([label, value]) => el("div", {}, el("b", {}, value), el("span", {}, label))));
  }

  flashSlip() {
    // Karar 4.4: kayma olduğunda sahnede kısa süre "SLIPPED".
    const tag = this.app.decisionTag;
    tag.textContent = "SLIPPED";
    tag.className = "tag tag-decision slipped";
    tag.hidden = false;
    clearTimeout(this.slipTimer);
    this.slipTimer = setTimeout(() => (tag.hidden = true), SLIP_TAG_MS);
  }

  /** Karar 4.6: sonuç penceresi; oturumdaki oran ajanın değerlendirme sonucunun yanında. */
  finish() {
    this.tally = addOutcome(this.tally, this.view.outcome);
    this.renderScore();
    const summary = resultSummary(this.frames, this.view.outcome);
    const escaped = this.tally.escaped ?? 0;
    const total = tallyTotal(this.tally);
    const agentRate = evaluationRate(this.evaluation, "q-learning");
    document.querySelector("#result-title").textContent = summary.title;
    document.querySelector("#result-body").replaceChildren(
      "Return ", el("b", {}, `${summary.totalReward >= 0 ? "+" : ""}${fmt.num(summary.totalReward)}`),
      ` · ${summary.treasure ? "treasure taken" : "no treasure"} · spotted ${summary.spotted} ${summary.spotted === 1 ? "time" : "times"}`);
    document.querySelector("#result-hint").textContent =
      `This session: ${escaped} / ${total} escaped (${rateText(escaped, total)}).` +
      (agentRate ? ` The trained agent escapes in ${agentRate} of evaluation episodes.` : "");
    document.querySelector("#result-again").textContent = `Play again · seed ${fmt.int(nextSeed(this.seed))}`;
    this.modal.hidden = false;
    document.querySelector("#result-again").focus();
  }

  closeResult() {
    this.modal.hidden = true;
  }

  playAgain() {
    this.start(nextSeed(this.seed));
  }
}
