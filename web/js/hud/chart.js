// Eğitimin tamamının sonuç oranı grafiği; tıklanan noktadaki bölüm açılır (karar 3.1).

import { episodeAtFraction, outcomeBuckets } from "../logic/history.js";
import { el } from "./hud.js";

const SERIES = [
  { key: "escaped", label: "escaped", color: "var(--escaped)" },
  { key: "detected", label: "detected / caught", color: "var(--detected)" },
  { key: "timeout", label: "timeout", color: "var(--timeout)", dash: "4 3" },
];

export function outcomeChart(history, onPick) {
  const buckets = outcomeBuckets(history);
  const box = el("div", { class: "chart", title: "Click to open the episode at this point" });
  const svgNs = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNs, "svg");
  svg.setAttribute("viewBox", "0 0 300 78");
  svg.setAttribute("preserveAspectRatio", "none");
  for (const y of [0.25, 0.5, 0.75]) {
    const grid = document.createElementNS(svgNs, "line");
    Object.entries({ x1: 0, x2: 300, y1: 3 + (1 - y) * 72, y2: 3 + (1 - y) * 72, stroke: "var(--line)", "stroke-width": 1, "vector-effect": "non-scaling-stroke" })
      .forEach(([k, v]) => grid.setAttribute(k, v));
    svg.append(grid);
  }
  for (const series of SERIES) {
    const line = document.createElementNS(svgNs, "polyline");
    const points = buckets.map((b, i) => `${((i + 0.5) / buckets.length) * 300},${3 + (1 - b[series.key]) * 72}`);
    Object.entries({ points: points.join(" "), fill: "none", stroke: series.color, "stroke-width": 1.6, "vector-effect": "non-scaling-stroke" })
      .forEach(([k, v]) => line.setAttribute(k, v));
    if (series.dash) line.setAttribute("stroke-dasharray", series.dash);
    svg.append(line);
  }
  const cursor = el("span", { class: "cursor", hidden: true });
  const hover = el("span", { class: "hover", hidden: true });
  box.append(svg, cursor, hover);

  const fractionOf = (event) => {
    const rect = box.getBoundingClientRect();
    return (event.clientX - rect.left) / rect.width;
  };
  box.addEventListener("mousemove", (e) => {
    const f = fractionOf(e);
    hover.hidden = false;
    hover.style.left = `${f * 100}%`;
    box.title = `Episode ${episodeAtFraction(history, f).toLocaleString("en-US")}: click to open`;
  });
  box.addEventListener("mouseleave", () => (hover.hidden = true));
  box.addEventListener("click", (e) => onPick(episodeAtFraction(history, fractionOf(e))));

  const legend = el("div", { class: "chart-legend" },
    ...SERIES.map((s) => {
      const swatch = el("i");
      swatch.style.background = s.color;
      return el("span", {}, swatch, s.label);
    }));
  const n = history.outcome.length;
  return {
    nodes: [box, legend],
    setCursor(episode) {
      cursor.hidden = episode === null;
      if (episode !== null) cursor.style.left = `${((episode + 0.5) / n) * 100}%`;
    },
  };
}
