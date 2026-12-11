// Live training modu (kararlar 2.1–2.6, 8.1; ekranlar 1, 2, 3, 8c): eğitimi başlatıp öğrenirken izlemek.
// Sunucu durumu WebSocket ile iter; kontroller (başlat, duraklat, hız…) REST ile gider.

import { api } from "../api.js";
import { outcomeChart } from "../hud/chart.js";
import { el, fmt, moreSection, renderDecisionTag, renderGuard, renderQPanel, selectEl } from "../hud/hud.js";
import { decisionAt } from "../logic/episode.js";
import {
  formatDuration,
  parseEpisodes,
  polylinePoints,
  returnRange,
  shouldFetchSample,
  stateText,
} from "../logic/live.js";
import { parseSeed } from "../logic/play.js";

const ACTIVE = ["running", "paused", "evaluating"];
const RECONNECT_MS = 2000;
const AGENT_LABEL = { "q-learning": "Q-learning", "shortest-path": "Shortest path", random: "Random" };
const SPEEDS = [["watch", "Watch every episode"], ["sample", "Sample"], ["full", "Full speed"]];
const OUTCOME_SERIES = [
  ["escaped", "var(--escaped)", null],
  ["detected", "var(--detected)", null],
  ["timeout", "var(--timeout)", "4 3"],
];
const CHART = { width: 300, height: 64 };

export class LiveTraining {
  constructor(app) {
    this.app = app;
    this.levels = null;
    this.form = { level: "level_02", guard: true, episodes: null, seed: 0, speed: "sample", every: 1000 };
    this.status = null;
    this.points = [];
    this.view = null; // "form" | "active" | "result"
    this.dismissed = null; // Sonucu kapatılıp forma dönülen eğitimin run_id'si
    this.sample = null;
    this.idle = true; // Oynatıcı gösterilen örneği bitirdi mi (Sample modu bunu bekler)
  }

  // ------------------------------------------------------------------ yaşam döngüsü
  async open() {
    this.isOpen = true;
    this.view = null; // Sağ panel başka bir sekmeye geçince değişti: yeniden çizilecek
    this.resetSample(); // Oynatıcı sekme değişirken temizlendi: en yeni örnek yeniden istenir
    this.app.player.onEnd = () => this.onEnd();
    if (!this.levels) this.levels = await api.levels();
    this.connect();
    this.render();
  }

  close() {
    this.isOpen = false;
    clearTimeout(this.reconnectTimer);
    this.socket?.close();
    this.socket = null;
  }

  connect() {
    if (this.socket) return;
    const socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/training`);
    this.socket = socket;
    socket.onmessage = (event) => this.onMessage(JSON.parse(event.data));
    socket.onclose = () => {
      if (this.socket !== socket) return;
      this.socket = null;
      // Karar 6.4: bağlantı koparsa 2 sn'de bir yeniden dene; eğitim sunucuda sürer.
      if (this.isOpen) this.reconnectTimer = setTimeout(() => this.isOpen && this.connect(), RECONNECT_MS);
    };
  }

  onMessage(message) {
    if (message.type === "maps") {
      this.app.setMaps(message.maps, `live · after episode ${fmt.int(message.episode)}`);
      return;
    }
    const previous = this.status;
    if (message.type === "snapshot") {
      this.points = message.points;
      if (message.status?.run_id !== previous?.run_id) this.resetSample();
    } else {
      this.points.push(...message.points);
    }
    this.status = message.status;
    const wasActive = previous && ACTIVE.includes(previous.state);
    const isActive = this.status && ACTIVE.includes(this.status.state);
    if (wasActive && !isActive) this.onTrainingEnded();
    this.render();
    this.maybeFetchSample();
  }

  /** Eğitim bitti / durdu: eğitim seçici yenilenir ki yeni eğitim diğer sekmelerde açılabilsin. */
  onTrainingEnded() {
    this.app.reloadRuns(this.status.run_id);
  }

  resetSample() {
    this.sample = null;
    this.idle = true;
    this.app.player.clear();
    this.app.scene.clearFrame();
    this.app.decisionTag.hidden = true;
  }

  // ------------------------------------------------------------------ hangi ekran?
  render() {
    if (!this.isOpen || !this.levels) return;
    const s = this.status;
    const view = !s || this.dismissed === s.run_id ? "form" : ACTIVE.includes(s.state) ? "active" : "result";
    if (view !== this.view || view === "result" && this.resultFor !== `${s.run_id}:${s.state}`) {
      this.view = view;
      if (view === "form") this.renderForm();
      if (view === "active") this.renderActive();
      if (view === "result") this.renderResult();
    }
    if (view === "active") this.updateActive();
  }

  // ------------------------------------------------------------------ ekran 1: başlatma formu
  renderForm() {
    this.resetSample();
    this.app.setMaps(null);
    const level = this.levelView(this.form.level) ?? this.levels[0];
    this.form.level = level.map.name;
    this.form.episodes ??= level.default_episodes;
    this.app.scene.setMap(level.map);

    const seg = (items, selected, onPick) => {
      const node = el("span", { class: "seg" }, ...items.map(([value, label]) =>
        el("button", { "aria-pressed": String(value === selected), onclick: () => { this.captureInputs(); onPick(value); } }, label)));
      return node;
    };
    const levelSelect = selectEl(this.levels.map((l) => [l.map.name, `${l.map.name} · ${l.map.width}×${l.map.height}`]),
      this.form.level, (name) => {
        this.captureInputs();
        const previous = this.levelView(this.form.level);
        if (this.form.episodes === previous?.default_episodes) this.form.episodes = this.levelView(name).default_episodes;
        this.form.level = name;
        this.view = null;
        this.render();
      }, "Level");
    const guardSeg = seg([[true, "On"], [false, "Off"]], this.form.guard, (on) => {
      this.form.guard = on;
      this.view = null;
      this.render();
    });
    this.episodesInput = el("input", { class: "input", value: fmt.int(this.form.episodes), "aria-label": "Episodes" });
    this.seedInput = el("input", { class: "input", value: String(this.form.seed), "aria-label": "Seed" });
    this.seedInput.addEventListener("change", () => this.updateTarget());
    this.targetEl = el("p", { class: "q-note" });

    const speedSeg = seg(SPEEDS, this.form.speed, (speed) => {
      this.form.speed = speed;
      this.view = null;
      this.render();
    });
    const everySeg = seg([[100, "100"], [1000, "1000"]], this.form.every, (every) => {
      this.form.every = every;
      this.view = null;
      this.render();
    });

    const field = (label, control) => el("div", { class: "field" }, el("span", { class: "muted" }, label), control);
    const setup = el("section", { class: "sec" }, el("h4", {}, "New training run"),
      field("Level", levelSelect), field("Guard", guardSeg), field("Episodes", this.episodesInput), field("Seed", this.seedInput),
      this.targetEl);
    // Hız ve öğrenme parametreleri açılır bölümde (karar 4d.1). Hız seçilmişse bölüm açık kalır ki seçim görünsün.
    const options = moreSection("Speed and parameters", { open: this.optionsOpen ?? false, onToggle: (open) => (this.optionsOpen = open) },
      el("div", { class: "row" }, speedSeg, this.form.speed === "sample" ? el("span", { class: "muted" }, "every", everySeg) : null),
      el("p", { class: "q-note" }, {
        watch: "Training waits until each episode has finished playing.",
        sample: `Training runs at full speed; every ${fmt.int(this.form.every)}th episode is recorded and the newest one is played.`,
        full: "The scene stays still; only the charts and the heatmap update.",
      }[this.form.speed]),
      el("p", { class: "q-note" }, "α 0.1 · γ 0.98 · ε 1.0 → 0.05 (defaults; experiments with other values are run from the terminal)"));
    this.startButton = el("button", { class: "btn primary block", onclick: () => this.start() }, "Start training");
    const previous = this.status && !ACTIVE.includes(this.status.state)
      ? el("button", { class: "btn block", onclick: () => { this.dismissed = null; this.view = null; this.render(); } }, "Back to last result")
      : null;
    this.app.side.replaceChildren(setup, options,
      el("div", { class: "bottom" },
        el("p", { class: "q-note" }, "Charts, Q-values and status appear once training starts. You can switch tabs while it runs."),
        this.startButton, previous));
    this.updateTarget();
  }

  /** Seçim düğmesine basılınca form yeniden çizilir; kutulara yazılmış geçerli değerler kaybolmasın. */
  captureInputs() {
    const episodes = parseEpisodes(this.episodesInput?.value ?? "");
    const seed = parseSeed(this.seedInput?.value ?? "");
    if (episodes !== null) this.form.episodes = episodes;
    if (seed !== null) this.form.seed = seed;
  }

  levelView(name) {
    return this.levels.find((l) => l.map.name === name);
  }

  readForm() {
    const episodes = parseEpisodes(this.episodesInput.value);
    const seed = parseSeed(this.seedInput.value);
    this.episodesInput.classList.toggle("invalid", episodes === null);
    this.episodesInput.title = episodes === null ? "Enter a whole number from 1 to 200,000" : "";
    this.seedInput.classList.toggle("invalid", seed === null);
    this.seedInput.title = seed === null ? "Enter a whole number from 0 to 2,147,483,647" : "";
    if (episodes !== null) this.form.episodes = episodes;
    if (seed !== null) this.form.seed = seed;
    return episodes !== null && seed !== null;
  }

  async updateTarget() {
    const seed = parseSeed(this.seedInput.value);
    if (seed === null) return;
    const target = await api.trainingTarget(this.form.level, seed, this.form.guard).catch(() => null);
    if (!target || this.view !== "form") return;
    this.targetEl.replaceChildren("Saves to ", el("code", {}, `models/${target.run_id}/`),
      target.exists ? el("span", { class: "warn" }, " · a run already exists here and will be replaced") : "");
  }

  /** Karar 2.4: klasör varsa önce onay (ekran 8c). */
  async start() {
    if (!this.readForm()) return;
    const f = this.form;
    this.startButton.disabled = true;
    try {
      const target = await api.trainingTarget(f.level, f.seed, f.guard);
      if (target.exists) {
        const what = target.stopped_at !== null
          ? `A stopped run (${fmt.int(target.stopped_at)} of ${fmt.int(target.episodes)} episodes)`
          : target.episodes !== null ? `A run with ${fmt.int(target.episodes)} episodes` : "A run";
        const ok = await this.app.confirm(`Overwrite ${target.run_id}?`,
          `${what} already exists in models/${target.run_id}/. Starting a new run deletes its Q-table, history, evaluation and checkpoints. This cannot be undone.`,
          "To keep it, cancel and choose a different seed.", "Overwrite and start");
        if (!ok) return;
      }
      const status = await api.startTraining({
        level: f.level, guard_enabled: f.guard, episodes: f.episodes, seed: f.seed,
        speed: f.speed, sample_every: f.every, overwrite: target.exists,
      });
      this.dismissed = null;
      this.points = [];
      this.status = status;
      this.resetSample();
      this.view = null;
      this.render();
      this.app.reloadRuns(); // Eski eğitimin üzerine yazıldıysa seçicide artık "incomplete"
    } catch (error) {
      this.app.showError("Could not start training", error.message);
    } finally {
      this.startButton.disabled = false;
    }
  }

  // ------------------------------------------------------------------ ekran 2: eğitim sürüyor
  renderActive() {
    const s = this.status;
    this.app.scene.setMap(this.levelView(s.level).map);
    this.progressEl = el("b");
    this.rateEl = el("span", { class: "muted" });
    this.epsText = el("span", { class: "mono" });
    this.epsBar = el("i");
    this.stateEl = el("p", { class: "q-note" });
    this.speedSeg = el("span", { class: "seg" }, ...SPEEDS.map(([value, label]) =>
      el("button", { "data-speed": value, onclick: () => this.setSpeed(value, s.sample_every) }, label === "Watch every episode" ? "Watch" : label)));
    this.everySeg = el("span", { class: "seg" }, ...[100, 1000].map((every) =>
      el("button", { "data-every": every, onclick: () => this.setSpeed("sample", every) }, String(every))));
    this.pauseButton = el("button", { class: "btn", onclick: () => this.control(this.status.state === "paused" ? "resume" : "pause") });
    this.stopButton = el("button", { class: "btn", onclick: () => this.control("stop") }, "Stop");
    this.continueButton = el("button", { class: "btn", onclick: () => this.advance(), title: "Skip the rest of this episode" }, "Continue training");
    const training = el("section", { class: "sec" }, el("h4", {}, `Training · ${s.run_id}`),
      el("div", { class: "row spread" }, this.progressEl, this.rateEl),
      el("div", { class: "row", style: "margin-top:4px" }, this.epsText, el("span", { class: "eps" }, this.epsBar)),
      el("div", { class: "row", style: "margin-top:8px" }, this.speedSeg, this.everySeg, this.pauseButton, this.stopButton, this.continueButton),
      this.stateEl);

    this.outcomeSvg = svgBox();
    this.returnSvg = svgBox();
    this.returnLabel = el("span", { class: "muted" });
    const legend = el("div", { class: "chart-legend" }, ...OUTCOME_SERIES.map(([key, color]) => {
      const swatch = el("i");
      swatch.style.background = color;
      return el("span", {}, swatch, key === "detected" ? "detected / caught" : key);
    }));
    const charts = el("section", { class: "sec" }, el("h4", {}, "Last 200 episodes"),
      el("div", { class: "chart live" }, this.outcomeSvg), legend,
      el("div", { class: "chart live", style: "margin-top:8px" }, this.returnSvg),
      el("div", { class: "chart-legend" }, el("span", {}, "mean return"), this.returnLabel));

    this.sampleHeading = el("h4");
    this.statsEl = el("div", { class: "stats" });
    this.qEl = el("div");
    this.guardEl = el("div");
    const sample = el("section", { class: "sec" }, this.sampleHeading, this.statsEl, this.guardEl, this.qEl);
    this.app.side.replaceChildren(training, charts, sample);
    this.chartPoints = -1;
    this.renderSamplePanel(null);
  }

  updateActive() {
    const s = this.status;
    this.progressEl.textContent = `Episode ${fmt.int(s.done)} / ${fmt.int(s.episodes)}`;
    this.rateEl.textContent = s.state === "evaluating" ? "" : `≈ ${s.episodes_per_second < 10 ? fmt.num(s.episodes_per_second) : fmt.int(Math.round(s.episodes_per_second))} ep/s · ${formatDuration(s.elapsed)}`;
    this.epsText.textContent = `ε ${fmt.num(s.epsilon, 3)}`;
    this.epsBar.style.width = `${s.epsilon * 100}%`;
    this.stateEl.textContent = stateText(s);
    const evaluating = s.state === "evaluating";
    this.speedSeg.querySelectorAll("button").forEach((b) => {
      b.setAttribute("aria-pressed", b.dataset.speed === s.speed);
      b.disabled = evaluating;
    });
    this.everySeg.hidden = s.speed !== "sample";
    this.everySeg.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", Number(b.dataset.every) === s.sample_every));
    this.pauseButton.textContent = s.state === "paused" ? "Resume" : "Pause";
    this.pauseButton.disabled = evaluating;
    this.stopButton.disabled = evaluating;
    this.continueButton.hidden = !s.waiting_for_viewer;
    if (this.points.length !== this.chartPoints) this.drawCharts();
    if (s.speed === "full" && this.sample) this.resetSample();
    if (!this.sample) this.renderSamplePanel(null);
  }

  drawCharts() {
    this.chartPoints = this.points.length;
    const xMax = this.status.episodes;
    const box = { xMax, yMin: 0, yMax: 1, ...CHART };
    this.outcomeSvg.replaceChildren(...gridLines([0.25, 0.5, 0.75]), ...OUTCOME_SERIES.map(([key, color, dash]) =>
      polyline(polylinePoints(this.points, key, box), color, dash)));
    const [yMin, yMax] = returnRange(this.points);
    const zero = CHART.height - ((0 - yMin) / (yMax - yMin)) * CHART.height;
    this.returnSvg.replaceChildren(...gridLines([zero / CHART.height].map((f) => 1 - f)),
      polyline(polylinePoints(this.points, "mean_return", { xMax, yMin, yMax, ...CHART }), "var(--vision)", null));
    const last = this.points.at(-1);
    this.returnLabel.textContent = last ? `${fmt.num(last.mean_return)} now · axis ${yMin} … +${yMax}` : "";
  }

  async setSpeed(speed, every) {
    try {
      this.status = await api.trainingSpeed(speed, every);
      if (speed === "full") this.resetSample();
      this.render();
    } catch (error) {
      this.app.showError("Could not change the speed", error.message);
    }
  }

  async control(action) {
    try {
      this.status = await api.trainingControl(action);
      this.render();
    } catch (error) {
      this.app.showError(`Could not ${action} the training`, error.message);
    }
  }

  // ------------------------------------------------------------------ örnek bölümler (karar 2.1)
  async maybeFetchSample() {
    if (this.fetching || this.view !== "active") return;
    if (!shouldFetchSample(this.status, this.sample?.episode ?? null, this.idle)) return;
    this.fetching = true;
    try {
      const sample = await api.trainingSample();
      if (this.view !== "active" || sample.episode === this.sample?.episode) return;
      this.sample = sample;
      this.idle = false;
      this.app.player.load(sample.frames);
    } catch {
      /* Örnek henüz yok ya da eğitim değişti: bir sonraki durum mesajında yeniden denenir */
    } finally {
      this.fetching = false;
    }
  }

  /** Oynatma son kareye geldi: Watch modunda eğitime "devam" denir, Sample'da en yeni örnek istenir. */
  onEnd() {
    this.idle = true;
    if (this.status?.speed === "watch" && this.status.waiting_for_viewer) this.advance();
    else this.maybeFetchSample();
  }

  async advance() {
    if (!this.sample) return;
    try {
      this.status = await api.trainingAdvance(this.sample.episode);
    } catch (error) {
      this.app.showError("Could not continue the training", error.message);
    }
  }

  showFrame(k, motion = null) {
    const d = this.sample;
    if (!d) return;
    const frame = d.frames[k];
    const decision = decisionAt(d.frames, k, d.actions);
    this.app.scene.showFrame(frame, decision, motion, k === d.frames.length - 1 ? d.outcome : null);
    this.app.refreshHeat(frame);
    renderDecisionTag(this.app.decisionTag, decision);
    this.renderSamplePanel(d, k, decision);
  }

  renderSamplePanel(d, k = 0, decision = null) {
    if (!this.sampleHeading) return;
    if (!d) {
      const full = this.status?.speed === "full";
      this.sampleHeading.textContent = "Sampled episode";
      this.statsEl.replaceChildren();
      this.guardEl.replaceChildren();
      this.qEl.replaceChildren(el("p", { class: "q-note" }, full
        ? "Full speed: no episodes are recorded. Switch to Watch or Sample to see the agent play."
        : "Waiting for the first recorded episode…"));
      return;
    }
    const frame = d.frames[k];
    const last = k === d.frames.length - 1;
    this.sampleHeading.textContent = last ? `Sampled episode ended: ${d.outcome}` : "Sampled episode";
    this.statsEl.replaceChildren(
      ...[["episode", fmt.int(d.episode)], ["step", `${k} / ${d.steps}`], ["return", fmt.num(frame.total_reward)]]
        .map(([label, value]) => el("div", {}, el("b", {}, value), el("span", {}, label))));
    renderQPanel(this.qEl, decision, d.actions);
    renderGuard(this.guardEl, frame.guard, this.status.alarm_threshold);
  }

  // ------------------------------------------------------------------ ekran 3: bitti / durdu / hata
  async renderResult() {
    const s = this.status;
    this.resultFor = `${s.run_id}:${s.state}`;
    this.resetSample();
    this.app.scene.setMap(this.levelView(s.level).map);
    const sections = [];
    const head = el("section", { class: "sec" }, el("h4", {}, stateText(s)));
    if (s.state === "failed") {
      head.append(el("p", {}, "The training stopped because of an error on the server:"), el("code", {}, s.error ?? "unknown error"),
        el("p", { class: "q-note" }, "Files written so far are in models/ but the run is incomplete. Start a new run to try again."));
    } else {
      head.append(el("p", {}, `${fmt.int(s.done)} episodes · ${formatDuration(s.elapsed)} · saved to `, el("code", {}, `models/${s.run_id}/`)));
    }
    sections.push(head);

    if (s.state === "finished" && s.evaluation) {
      const table = el("table", { class: "list eval" },
        el("thead", {}, el("tr", {}, ...["Agent", "Escape", "Detected", "Timeout", "Steps"].map((h) => el("th", {}, h)))),
        el("tbody", {}, ...s.evaluation.map((r) => el("tr", { class: r.agent === "q-learning" ? "sel" : "" },
          el("td", {}, AGENT_LABEL[r.agent] ?? r.agent), el("td", {}, pct(r.success_rate)), el("td", {}, pct(r.detection_rate)),
          el("td", {}, pct(r.timeout_rate)), el("td", {}, fmt.num(r.mean_steps))))));
      sections.push(el("section", { class: "sec" }, el("h4", {}, `Greedy evaluation · ${fmt.int(s.evaluation[0].episodes)} episodes`), table));
    } else if (s.state === "stopped") {
      sections.push(el("section", { class: "sec" }, el("p", { class: "q-note" },
        "Not evaluated because the training was stopped early. The saved episodes can still be opened in the Episodes tab."),
      el("code", {}, `python -m shadow_heist.cli.evaluate --run ${s.run_id}`)));
    }

    const chartSec = el("section", { class: "sec" }, el("h4", {}, "Whole run · click to open an episode"));
    sections.push(chartSec);
    const open = (mode) => this.app.openRun(s.run_id, mode);
    sections.push(el("div", { class: "row" },
      s.state !== "failed" ? el("button", { class: "btn primary", onclick: () => open("viewer") }, "Open in Episodes") : null,
      s.state === "finished" ? el("button", { class: "btn", onclick: () => open("trained") }, "Watch the trained agent") : null,
      el("button", { class: "btn", onclick: () => { this.dismissed = s.run_id; this.view = null; this.render(); } }, "New run")));
    this.app.side.replaceChildren(...sections);

    if (s.state === "failed") return chartSec.remove();
    try {
      const [history, maps] = await Promise.all([api.history(s.run_id), api.valueMap(s.run_id)]);
      if (this.resultFor !== `${s.run_id}:${s.state}` || this.view !== "result") return;
      const chart = outcomeChart(history, (n) => this.app.openRun(s.run_id, "viewer", n));
      chartSec.append(...chart.nodes);
      this.app.setMaps(maps, "final Q-table");
    } catch (error) {
      chartSec.append(el("p", { class: "q-note" }, `The saved run could not be read: ${error.message}`));
    }
  }
}

function pct(v) {
  return `${(v * 100).toFixed(1)}%`;
}

function svgBox() {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${CHART.width} ${CHART.height}`);
  svg.setAttribute("preserveAspectRatio", "none");
  return svg;
}

function polyline(points, color, dash) {
  const line = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
  Object.entries({ points, fill: "none", stroke: color, "stroke-width": 1.6, "vector-effect": "non-scaling-stroke" })
    .forEach(([k, v]) => line.setAttribute(k, v));
  if (dash) line.setAttribute("stroke-dasharray", dash);
  return line;
}

function gridLines(fractions) {
  return fractions.map((f) => {
    const y = CHART.height * (1 - f);
    const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
    Object.entries({ x1: 0, x2: CHART.width, y1: y, y2: y, stroke: "var(--line)", "stroke-width": 1, "vector-effect": "non-scaling-stroke" })
      .forEach(([k, v]) => line.setAttribute(k, v));
    return line;
  });
}
