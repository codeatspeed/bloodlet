// Blood running off the lower edge of the red field. How far it has run follows a level from 0 to 1.
const edge = document.querySelector<SVGSVGElement>(".edge")!, path = edge.querySelector("path")!;
/** Always the same runs: [place across, width, reach, how late it starts]. */
const RUNS = [[0.03, 15, 0.5, 0.1], [0.085, 9, 0.28, 0.35], [0.15, 19, 0.85, 0.05], [0.2, 8, 0.36, 0.5], [0.29, 12, 0.42, 0.25], [0.37, 9, 0.7, 0.6], [0.44, 17, 0.56, 0.12], [0.53, 10, 0.3, 0.4], [0.6, 14, 0.94, 0.3], [0.665, 8, 0.4, 0.7], [0.74, 18, 0.62, 0], [0.82, 10, 0.34, 0.45], [0.88, 13, 0.78, 0.2], [0.955, 16, 0.48, 0.15]];

let level = Number(edge.dataset.level);
export function bleed(to: number) {
  level = to;
  const w = edge.clientWidth, tall = edge.clientHeight - 12;
  // A narrow screen has room for fewer.
  const runs = RUNS.filter((_, i) => w > 720 || i % 2 === 0);
  let d = "M0 0V3";
  for (const [at, width, reach, late] of runs) {
    const x = at * w, r = width / 2, len = r + 6 + Math.max(0, (level - late * 0.6) / (1 - late * 0.6)) * reach * tall, f = Math.min(r * 1.6, len * 0.5);
    d += `H${x - r - f}Q${x - r * 0.8} 3 ${x - r * 0.8} ${3 + f}L${x - r} ${len - r}A${r} ${r} 0 0 0 ${x + r} ${len - r}L${x + r * 0.8} ${3 + f}Q${x + r * 0.8} 3 ${x + r + f} 3`;
  }
  path.setAttribute("d", `${d}H${w}V0Z`);
}
new ResizeObserver(() => bleed(level)).observe(edge);
