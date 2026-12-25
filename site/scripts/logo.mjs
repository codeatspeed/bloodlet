// Draws the bloodlet wordmark and icon, and writes every file that uses them.
//
//   node scripts/logo.mjs
//
// It is the title of the app: the same letters on the same grid of pixels, read from
// src/ui/blood.blood, soaked from below and dripping.
import { readFileSync, writeFileSync } from "node:fs";

const at = (path) => new URL(path, import.meta.url);
const source = readFileSync(at("../../src/ui/blood.blood"), "utf8");
const WIDE = 5, TALL = 6, STEP = WIDE + 1;
const bits = source.match(/const GLYPHS[^=]*= \[([\s\S]*?)\n\]/)[1].match(/0b[01]+/g).map(Number);
const letters = Array.from({ length: bits.length / TALL }, (_, i) => bits.slice(i * TALL, (i + 1) * TALL));

/** From this row down the letters are soaked. */
const SOAKED = 3;
/** How many pixels run down below the word, by column. They fade as they go. */
const RUNS = { 2: 2, 8: 1, 14: 4, 20: 2, 26: 3, 32: 5, 38: 2, 44: 3 };
const FADE = [1, 0.8, 0.58, 0.38, 0.2];

/** Pixels as one path of runs, so that no seams show between them. */
function path(on, cols, from, to) {
  let d = "";
  for (let y = from; y < to; y++) for (let x = 0; x < cols; x++) {
    if (!on(x, y)) continue;
    let end = x;
    while (end < cols && on(end, y)) end++;
    d += `M${x} ${y}H${end}V${y + 1}H${x}Z`;
    x = end;
  }
  return d;
}
function draw(word, runs, ink, red) {
  const cols = word.length * STEP - 1, lit = (x, y) => y < TALL && x % STEP < WIDE && (word[Math.floor(x / STEP)][y] >> (WIDE - 1 - x % STEP) & 1) === 1;
  let out = `<path d="${path(lit, cols, 0, SOAKED)}" fill="${ink}"/><path d="${path(lit, cols, SOAKED, TALL)}" fill="${red}"/>`;
  FADE.forEach((opacity, i) => {
    const d = Object.entries(runs).filter(([, n]) => n > i).map(([x]) => `M${x} ${TALL + i}h1v1h-1z`).join("");
    if (d) out += `<path d="${d}" fill="${red}"${opacity < 1 ? ` opacity="${opacity}"` : ""}/>`;
  });
  return { out, cols };
}

const word = (ink, red, title = "") => {
  const { out, cols } = draw(letters, RUNS, ink, red);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${cols} ${TALL + FADE.length}" shape-rendering="crispEdges"${title ? ` role="img" aria-label="${title}"` : ' aria-hidden="true"'}>${out}</svg>\n`;
};
// The icon is the `B` on a grid of 16, so that it stays sharp at the sizes icons have.
const icon = () => {
  const { out } = draw([letters[0]], { 2: 1 }, "#f6f1f0", "#ff2f43");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><rect width="16" height="16" rx="2.6" fill="#0a0a0c"/><g transform="translate(3 1) scale(2)" shape-rendering="crispEdges">${out}</g></svg>\n`;
};

writeFileSync(at("../src/components/Logo.astro"), "---\n// Drawn by scripts/logo.mjs.\n---\n" + word("currentColor", "var(--drip)"));
writeFileSync(at("../../assets/logo.svg"), word("#17090c", "#c4122d", "bloodlet"));
writeFileSync(at("../../assets/logo-dark.svg"), word("#f6f1f0", "#ff2f43", "bloodlet"));
writeFileSync(at("../../assets/icon.svg"), icon());
writeFileSync(at("../public/favicon.svg"), icon());
