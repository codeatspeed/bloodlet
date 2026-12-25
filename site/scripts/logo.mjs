// Draws the bloodlet wordmark and icon, and writes every file that uses them.
//
//   node scripts/logo.mjs
//
// The letters are one tube of constant width, as in bloodmap. The bowls hold blood, and hold less of
// it from letter to letter; what they lost runs out of the second `l`.
import { writeFileSync } from "node:fs";

const TUBE = 14, TOP = 58, BASE = 116, BOWL = 38, R = BOWL / 2;
const n = (x) => +x.toFixed(1);
const bowl = (x) => `M${x + R} ${TOP}a${R} ${R} 0 0 1 ${R} ${R}v${BASE - TOP - BOWL}a${R} ${R} 0 0 1 ${-BOWL} 0v${-(BASE - TOP - BOWL)}a${R} ${R} 0 0 1 ${R} ${-R}Z`;
const stem = (x, y0, y1) => `M${x} ${y0}V${y1}`;

/** What a bowl of the given inside holds when `full` of it is left: flat on top, round below. */
function pool(x0, x1, y0, y1, full) {
  const r = (x1 - x0) / 2, cx = (x0 + x1) / 2, y = y1 - (y1 - y0) * full;
  // How far the surface reaches to either side of the middle, at this height.
  const half = (at) => at < y0 + r ? Math.sqrt(Math.max(0, r * r - (y0 + r - at) ** 2)) : at > y1 - r ? Math.sqrt(Math.max(0, r * r - (at - y1 + r) ** 2)) : r;
  const h = half(y);
  if (y >= y1 - r) return `M${n(cx - h)} ${n(y)}H${n(cx + h)}A${n(r)} ${n(r)} 0 0 1 ${n(cx - h)} ${n(y)}Z`;
  const top = y < y0 + r ? `M${n(cx - h)} ${n(y)}H${n(cx + h)}A${n(r)} ${n(r)} 0 0 1 ${n(x1)} ${n(y0 + r)}` : `M${n(x0)} ${n(y)}H${n(x1)}`;
  const back = y < y0 + r ? `V${n(y0 + r)}A${n(r)} ${n(r)} 0 0 1 ${n(cx - h)} ${n(y)}Z` : "Z";
  return `${top}V${n(y1 - r)}A${n(r)} ${n(r)} 0 0 1 ${n(x0)} ${n(y1 - r)}${back}`;
}
/** Blood running down from `y0`: a neck that thins, and a drop hanging from it at `y1`. */
const hang = (x, y0, y1, w, r) => `M${n(x - w)} ${y0}C${n(x - w)} ${n(y0 + (y1 - y0) * 0.42)} ${n(x - 2.2)} ${n(y0 + (y1 - y0) * 0.38)} ${n(x - 2.4)} ${n(y1 - r * 2)}C${n(x - 2.6)} ${n(y1 - r * 1.3)} ${n(x - r)} ${n(y1 - r * 0.9)} ${n(x - r)} ${y1}A${r} ${r} 0 0 0 ${n(x + r)} ${y1}C${n(x + r)} ${n(y1 - r * 0.9)} ${n(x + 2.6)} ${n(y1 - r * 1.3)} ${n(x + 2.4)} ${n(y1 - r * 2)}C${n(x + 2.2)} ${n(y0 + (y1 - y0) * 0.38)} ${n(x + w)} ${n(y0 + (y1 - y0) * 0.42)} ${n(x + w)} ${y0}Z`;
/** A drop on its own, its point up. */
const drop = (x, y, r) => `M${x} ${n(y - r * 2.5)}C${n(x + r * 0.35)} ${n(y - r * 1.5)} ${n(x + r)} ${n(y - r * 0.9)} ${n(x + r)} ${y}A${r} ${r} 0 0 1 ${n(x - r)} ${y}C${n(x - r)} ${n(y - r * 0.9)} ${n(x - r * 0.35)} ${n(y - r * 1.5)} ${x} ${n(y - r * 2.5)}Z`;

const b = 34, l = 98, o = 124, d = 226, l2 = 291, e = 318, t = 391;
const tubes = [
  stem(b, 16, BASE), bowl(b),
  stem(l, 16, BASE),
  bowl(o), bowl(o + BOWL),
  bowl(d), stem(d + BOWL, 16, BASE),
  stem(l2, 16, BASE),
  `M${e} 88H${e + BOWL}V${TOP + R}a${R} ${R} 0 0 0 ${-BOWL} 0V${BASE - R}a${R} ${R} 0 0 0 ${R} ${R}c6.500 0 11.500-2 15-5.500`,
  `M${t} 32V${BASE - 15}a15 15 0 0 0 15 15h6M${t - 15} ${TOP}H${t + 20}`,
].join("");
const hold = (x, full) => pool(x + TUBE / 2 - 0.5, x + BOWL - TUBE / 2 + 0.5, TOP + TUBE / 2 - 0.5, BASE - TUBE / 2 + 0.5, full);
const blood = [hold(b, 0.9), hold(o, 0.68), hold(o + BOWL, 0.46), hold(d, 0.24), hang(l2, BASE, 154, TUBE / 2, 7.5), drop(l2, 184, 5.5)].join("");

const word = (ink, red, title = "") => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="26 8 394 184"${title ? ` role="img" aria-label="${title}"` : ' aria-hidden="true"'}><path d="${blood}" fill="${red}"/><path d="${tubes}" fill="none" stroke="${ink}" stroke-width="${TUBE}" stroke-linecap="round" stroke-linejoin="round"/></svg>\n`;

// The icon is the `b`, its bowl half drained and the rest leaving below.
const icon = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="16" fill="#0a0a0c"/>`
  + `<path d="${pool(35, 65, 37, 70, 0.6)}${hang(28, 66, 89, 6.5, 6)}" fill="#ff2436"/>`
  + `<path d="M28 14V66M50 31a22 22 0 0 1 22 22a22 22 0 0 1 -44 0a22 22 0 0 1 22 -22Z" fill="none" stroke="#f6f1f0" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/></svg>\n`;

const at = (path) => new URL(path, import.meta.url);
writeFileSync(at("../src/components/Logo.astro"), "---\n// Drawn by scripts/logo.mjs.\n---\n" + word("currentColor", "var(--drip)"));
writeFileSync(at("../../assets/logo.svg"), word("#14090b", "#c8102e", "bloodlet"));
writeFileSync(at("../../assets/logo-dark.svg"), word("#f6f1f0", "#ff2436", "bloodlet"));
writeFileSync(at("../../assets/icon.svg"), icon);
writeFileSync(at("../public/favicon.svg"), icon);
