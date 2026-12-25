// Plays a recorded terminal on a canvas. Blocks, shades and braille are drawn as shapes, so that they
// meet without gaps as they do in a terminal; everything else is text.
import { bleed } from "./edge";

type Run = [at: number, style: number, text: string];
interface Tape { cols: number; rows: number; styles: [fg: string, bg: string, bold: number][]; frames: [ms: number, runs: Run[]][] }
const END = 15;
const at = document.querySelector<HTMLElement>("#replay")!, canvas = at.querySelector("canvas")!, pen = canvas.getContext("2d")!;
const play = at.querySelector<HTMLButtonElement>(".play")!, range = at.querySelector("input")!, head = at.querySelector<HTMLElement>(".head")!;
const [burnText, wasteText] = at.querySelectorAll(".now b"), views = [...at.querySelectorAll<HTMLButtonElement>("[data-view]")];
const demo: { burn: number[]; wasted: number[] } = JSON.parse(document.querySelector("#demo")!.textContent!);
const narrow = matchMedia("(max-width: 47.99rem)"), still = matchMedia("(prefers-reduced-motion: reduce)").matches;

let tape: Tape | null = null, chars: string[] = [], styles: number[] = [], shown = 0;
let view = "main", time = still ? 9 : 0, playing = !still, visible = true, last = 0, asked = 0;
let w = 0, h = 0;

function shape(c: string, x: number, y: number): boolean {
  const u = c.codePointAt(0)!, px = (v: number) => Math.round(v + 1e-6), // Two neighbours reach their shared edge by different sums.
    box = (l: number, t: number, r: number, b: number) => pen.fillRect(px(x + l * w), px(y + t * h), px(x + r * w) - px(x + l * w), px(y + b * h) - px(y + t * h));
  if (u === 0x2580) box(0, 0, 1, 0.5);
  else if (u >= 0x2581 && u <= 0x2588) box(0, 1 - (u - 0x2580) / 8, 1, 1);
  else if (u >= 0x2589 && u <= 0x258f) box(0, 0, (0x2590 - u) / 8, 1);
  else if (u >= 0x2591 && u <= 0x2593) { pen.globalAlpha = (u - 0x2590) / 4; box(0, 0, 1, 1); pen.globalAlpha = 1; }
  else if (u === 0x2500) box(0, 0.48, 1, 0.53);
  else if (u >= 0x2800 && u <= 0x28ff) {
    const dots = u - 0x2800, r = Math.max(0.7, w * 0.17);
    // Dots 1 to 6 go down the two columns, 7 and 8 lie below them.
    [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [1, 2], [0, 3], [1, 3]].forEach(([cx, cy], i) => {
      if (dots >> i & 1) { pen.beginPath(); pen.arc(x + (0.27 + cx * 0.46) * w, y + (0.125 + cy * 0.25) * h, r, 0, 7); pen.fill(); }
    });
  } else return false;
  return true;
}
function cell(i: number) {
  const t = tape!, x = (i % t.cols) * w, y = Math.floor(i / t.cols) * h, [fg, bg, bold] = t.styles[styles[i]];
  pen.fillStyle = bg || "#0a0a0c";
  shape("\u2588", x, y);
  if (chars[i] === " ") return;
  pen.fillStyle = fg || "#d9d5d6";
  if (shape(chars[i], x, y)) return;
  pen.font = `${bold ? 700 : 400} ${w / 0.6}px "Commit Mono", ui-monospace, monospace`;
  pen.fillText(chars[i], x, y + h * 0.72);
}
function clear() { chars = Array(tape!.cols * tape!.rows).fill(" "); styles = Array(chars.length).fill(0); shown = 0; }
function resize() {
  if (!tape) return;
  const scale = Math.min(devicePixelRatio || 1, 2);
  canvas.width = Math.round(canvas.clientWidth * scale); canvas.height = Math.round(canvas.clientHeight * scale);
  w = canvas.width / tape.cols; h = canvas.height / tape.rows;
  for (let i = 0; i < chars.length; i++) cell(i);
}
/** Brings the screen to the current time. */
function draw() {
  if (tape) {
    const back = shown > 0 && tape.frames[shown - 1][0] > time * 1000, dirty = new Set<number>();
    if (back) { clear(); for (let i = 0; i < chars.length; i++) dirty.add(i); }
    for (; shown < tape.frames.length && tape.frames[shown][0] <= time * 1000; shown++)
      for (const [from, style, text] of tape.frames[shown][1]) [...text].forEach((c, k) => { chars[from + k] = c; styles[from + k] = style; dirty.add(from + k); });
    dirty.forEach(cell);
  }
  const step = Math.min(demo.burn.length - 1, Math.floor(time * 2)), burn = demo.burn[step], waste = demo.wasted[step];
  burnText.textContent = `$${burn.toFixed(2)}`; wasteText.textContent = `$${waste.toFixed(2)}`;
  head.style.left = `${(time / END) * 100}%`;
  range.value = String(time);
  range.setAttribute("aria-valuetext", `Second ${time.toFixed(0)}: $${burn.toFixed(2)} a minute, $${waste.toFixed(2)} wasted`);
  // Between two snapshots the waste rises evenly, so the blood does not jump.
  const next = demo.wasted[Math.min(step + 1, demo.wasted.length - 1)];
  bleed(0.04 + 0.96 * (view === "calm" ? 0 : (waste + (next - waste) * (time * 2 - step)) / demo.wasted.at(-1)!));
}
function label() { play.textContent = playing ? "Pause" : time >= END ? "Replay" : "Play"; }
async function load() {
  const mine = ++asked;
  try {
    const got: Tape = await (await fetch(`${at.dataset.from}${view}-${narrow.matches ? "narrow" : "wide"}.json`)).json();
    await document.fonts.load('16px "Commit Mono"');
    if (mine !== asked) return;
    tape = got; clear(); draw(); resize();
  } catch { if (mine === asked) at.querySelector("figcaption p")!.textContent = "The recording did not load. Reload the page to try again."; }
}
function tick(now: number) {
  const passed = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (playing && visible && tape) {
    time = Math.min(END, time + passed);
    if (time >= END) { playing = false; label(); }
    draw();
  }
  if (playing && visible) requestAnimationFrame(tick);
}
const go = () => { last = performance.now(); requestAnimationFrame(tick); };
play.addEventListener("click", () => { if (time >= END) time = 0; playing = !playing; label(); draw(); if (playing) go(); });
range.addEventListener("input", () => { time = Number(range.value); playing = false; label(); draw(); });
views.forEach((b) => b.addEventListener("click", () => { view = b.dataset.view!; views.forEach((x) => x.setAttribute("aria-pressed", String(x === b))); load(); }));
narrow.addEventListener("change", load);
new ResizeObserver(resize).observe(canvas);
new IntersectionObserver(([e]) => { const was = visible; visible = e.isIntersecting; if (visible && !was && playing) go(); }).observe(canvas);
label(); load(); go();
