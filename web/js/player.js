// Alt oynatma çubuğu (karar 3.4, 3.5, 4d.5): oynat/duraklat, kare ileri/geri, zaman çubuğu, olay işaretleri, hız.
// Başa dönmek için zaman çubuğu başa çekilir.

import { EVENT_KINDS, eventMarkers } from "./logic/episode.js";

const STEPS_PER_SECOND_AT_1X = 6;

export class Player {
  constructor(root, onFrame) {
    this.root = root;
    this.onFrame = onFrame;
    this.onEnd = null; // Oynatma kendiliğinden son kareye ulaşınca çağrılır (Trained agent: sonraki bölüm)
    this.frames = [];
    this.index = 0;
    this.speed = 1;
    this.timer = null;
    this.scrubber = root.querySelector("#scrubber");
    this.markers = root.querySelector("#markers");
    this.count = root.querySelector("#step-count");
    this.playButton = root.querySelector('[data-act="toggle"]');

    root.querySelector('[data-act="prev"]').addEventListener("click", () => this.step(-1));
    root.querySelector('[data-act="next"]').addEventListener("click", () => this.step(1));
    this.playButton.addEventListener("click", () => this.toggle());
    this.scrubber.addEventListener("input", () => this.seek(Number(this.scrubber.value), { keepPlaying: true }));
    this.speedSelect = root.querySelector("#speed-select");
    this.speedSelect.addEventListener("change", () => this.setSpeed(Number(this.speedSelect.value)));
    this.setSpeed(1);
    this.setEnabled(false);
  }

  setEnabled(enabled) {
    this.root.classList.toggle("disabled", !enabled);
  }

  /** `markers: false`: olay işaretleri çizilmez (karşılaştırmada çubuk dört bölümün ortak saatidir). */
  load(frames, { autoplay = true, markers = true } = {}) {
    this.pause();
    this.frames = frames;
    this.scrubber.max = String(Math.max(0, frames.length - 1));
    if (markers) this.renderMarkers();
    else this.markers.replaceChildren();
    this.setEnabled(frames.length > 0);
    this.seek(0);
    if (autoplay) this.play();
  }

  clear() {
    this.pause();
    this.frames = [];
    this.markers.replaceChildren();
    this.count.textContent = "– / –";
    this.scrubber.value = "0"; // Boş oynatıcıda düğme eski bölümün konumunda kalmasın
    this.setEnabled(false);
  }

  renderMarkers() {
    this.markers.replaceChildren();
    const last = Math.max(1, this.frames.length - 1);
    for (const event of eventMarkers(this.frames)) {
      const kind = EVENT_KINDS[event.kind];
      const button = document.createElement("button");
      button.className = event.kind;
      button.textContent = kind.symbol;
      button.title = `${kind.label} (step ${event.step})`;
      button.style.left = `${(event.step / last) * 100}%`;
      button.addEventListener("click", () => this.seek(event.step));
      this.markers.append(button);
    }
  }

  /** Adım aralığı (ms); sahne karakterleri bu sürenin bir kısmında kaydırır. */
  stepMs() {
    return 1000 / (STEPS_PER_SECOND_AT_1X * this.speed);
  }

  /** `animate`: yalnızca oynatma sırasındaki bir sonraki kareye geçişte true (karar 4b.6: atlamalar anında). */
  seek(index, { keepPlaying = false, animate = false } = {}) {
    if (this.frames.length === 0) return;
    if (!keepPlaying) this.pause();
    this.index = Math.max(0, Math.min(this.frames.length - 1, index));
    this.scrubber.value = String(this.index);
    this.count.textContent = `${this.index} / ${this.frames.length - 1}`;
    this.onFrame(this.index, animate ? { stepMs: this.stepMs() } : null);
  }

  step(delta) {
    this.seek(this.index + delta);
  }

  play() {
    if (this.frames.length === 0) return;
    if (this.index >= this.frames.length - 1) this.seek(0);
    this.pause();
    this.timer = setInterval(() => {
      if (this.index >= this.frames.length - 1) {
        this.pause();
        return this.onEnd?.();
      }
      this.seek(this.index + 1, { keepPlaying: true, animate: true });
    }, this.stepMs());
    this.playButton.textContent = "❚❚";
  }

  pause() {
    clearInterval(this.timer);
    this.timer = null;
    this.playButton.textContent = "▶";
  }

  toggle() {
    if (this.timer) this.pause();
    else this.play();
  }

  setSpeed(speed) {
    this.speed = speed;
    this.speedSelect.value = String(speed);
    if (this.timer) this.play();
  }
}
