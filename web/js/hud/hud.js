// Sağ paneldeki durum kutusu, Q paneli ve gardiyan bilgisi (kararlar 5.6, 5.7, 6.1).

export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (value !== false && value !== null && value !== undefined) node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

export const fmt = {
  num: (v, digits = 1) => (v === null || v === undefined ? "–" : Number(v).toFixed(digits)),
  int: (v) => Number(v).toLocaleString("en-US"),
};

/** Q paneli: 5 yatay çubuk; seçilen eylem dolu, açgözlü en iyi eylem ★ (karar 5.7). */
export function renderQPanel(container, decision, actions) {
  container.replaceChildren();
  if (!decision) {
    container.append(el("p", { class: "q-note" }, "No decision at this step: the episode has ended."));
    return;
  }
  const values = decision.qValues;
  // Çubuklar 0 çizgisinden sağa (artı) ya da sola (eksi) uzanır; ölçek bu karedeki en büyük mutlak değer.
  const scale = Math.max(1, ...values.map(Math.abs));
  const hasNegative = values.some((v) => v < 0);
  const zero = hasNegative ? 50 : 0;
  const grid = el("div", { class: "q" });
  actions.forEach((name, i) => {
    const v = values[i];
    const width = (Math.abs(v) / scale) * (hasNegative ? 50 : 100);
    const left = v >= 0 ? zero : zero - width;
    const isBest = decision.best.includes(i);
    const isChosen = decision.chosen === i;
    const bar = el("i");
    bar.style.left = `${left}%`;
    bar.style.width = `${width}%`;
    const track = el("span", { class: `track${isChosen ? " chosen" : ""}${isChosen && !decision.explored ? " exploit" : ""}` }, bar);
    if (hasNegative) {
      const line = el("span", { class: "zero" });
      line.style.left = "50%";
      track.append(line);
    }
    grid.append(el("span", { class: `name${isBest ? " best" : ""}` }, `${name}${isBest ? " ★" : ""}`), track, el("span", { class: "val" }, fmt.num(v)));
  });
  container.append(grid);
}

/** Bu karede verilecek kararın etiketi (EXPLORE / EXPLOIT). */
export function renderDecisionTag(tagEl, decision) {
  tagEl.hidden = !decision;
  if (!decision) return;
  tagEl.textContent = decision.explored ? "EXPLORE" : "EXPLOIT";
  tagEl.className = `tag tag-decision ${decision.explored ? "explore" : "exploit"}`;
}

/** Gardiyanın durumu tek satırda (karar 4d.1): renkli nokta, ne yaptığı ve şüphe metresi. */
export function renderGuard(container, guard, alarmThreshold) {
  container.replaceChildren();
  container.className = "guard-line";
  if (!guard) {
    container.append(el("span", { class: "muted" }, "No guard in this run."));
    return;
  }
  const investigating = guard.mode === "INVESTIGATE";
  const meter = el("span", { class: "meter", title: `Suspicion ${guard.suspicion} / ${alarmThreshold}` });
  for (let i = 0; i < alarmThreshold; i++) meter.append(el("i", { class: i < guard.suspicion ? "on" : "" }));
  container.append(
    el("span", { class: `dot ${investigating ? "alarm" : "patrol"}`, title: guard.mode }),
    el("span", {}, investigating ? "Guard is investigating" : "Guard is patrolling"),
    el("span", { class: "muted suspicion" }, "suspicion"),
    meter,
  );
}

/** Açılır liste. `options`: [değer, yazı] çiftleri; seçim değişince `onChange(değer)`. */
export function selectEl(options, value, onChange, label) {
  const select = el("select", { class: "select wide", "aria-label": label },
    ...options.map(([v, text]) => el("option", { value: String(v) }, text)));
  select.value = String(value);
  select.addEventListener("change", () => onChange(select.value));
  return select;
}

/** Etiketli alan: üstte küçük etiket, altında kontrol. */
export function labelled(label, control) {
  return el("div", { class: "labelled" }, el("span", { class: "label" }, label), control);
}

/** Açılır ayrıntı bölümü (karar 4d.1). `onToggle(açık mı)` isteğe bağlı. */
export function moreSection(title, { open = false, onToggle = null } = {}, ...children) {
  const details = el("details", { class: "more", open }, el("summary", {}, title), ...children);
  if (onToggle) details.addEventListener("toggle", () => onToggle(details.open));
  return details;
}

/** Büyük sonuç: { value, caption } yazılır, `hint` varsa altında komut olarak. */
export function renderHeadline(container, { value, caption, hint }) {
  container.replaceChildren(el("div", { class: "big" }, value), el("div", { class: "muted" }, caption));
  if (hint) container.append(el("code", { class: "hint-code" }, hint));
}

/** Adım bilgisi tek satırda: "step 16 / 60 · return −16.0 · …". */
export function stepLine(parts) {
  return el("p", { class: "step-line mono" }, parts.filter(Boolean).join("  ·  "));
}
