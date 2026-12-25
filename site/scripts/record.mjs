// Records what `bloodlet --demo` draws and prints, for the replay on the website.
//
//   node scripts/record.mjs <bloodlet binary>
//
// Runs it in tmux, reads the screen about twelve times a second, and stores what changed.
import { execFile, execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { promisify } from "node:util";

const bin = process.argv[2];
if (!bin) { console.error("usage: record.mjs <bloodlet binary>"); process.exit(2); }
const run = promisify(execFile), SECONDS = 15, EVERY_MS = 80;
const out = (path, data) => writeFileSync(new URL(`../${path}`, import.meta.url), JSON.stringify(data));
mkdirSync(new URL("../public/replay/", import.meta.url), { recursive: true });

/** The cells of a captured screen, each as [character, style]. */
function cells(text, cols, rows, styles) {
  const grid = Array.from({ length: cols * rows }, () => [" ", 0]);
  let fg = "", bg = "", bold = false;
  text.split("\n").slice(0, rows).forEach((line, y) => {
    let x = 0;
    for (const [, codes, char] of line.matchAll(/\x1b\[([\d;:]*)m|([^\x1b])/gu)) {
      if (char === undefined) {
        const c = codes.split(/[;:]/).map(Number);
        for (let i = 0; i < c.length; i++) {
          if (c[i] === 0) { fg = bg = ""; bold = false; }
          else if (c[i] === 1) bold = true;
          else if (c[i] === 22) bold = false;
          else if (c[i] === 39) fg = "";
          else if (c[i] === 49) bg = "";
          else if ((c[i] === 38 || c[i] === 48) && c[i + 1] === 2) {
            const hex = "#" + c.slice(i + 2, i + 5).map((v) => v.toString(16).padStart(2, "0")).join("");
            if (c[i] === 38) fg = hex; else bg = hex;
            i += 4;
          }
        }
        continue;
      }
      // An empty cell has no use for a text colour.
      const key = [char === " " ? "" : fg, bg, bold && char !== " " ? 1 : 0].join();
      if (!styles.has(key)) styles.set(key, styles.size);
      if (x < cols) grid[y * cols + x++] = [char, styles.get(key)];
    }
  });
  return grid;
}

async function record(name, cols, rows, keys, ...flags) {
  const tmux = (...a) => run("tmux", ["-L", `rec-${name}`, "-f", "/dev/null", ...a], { maxBuffer: 1 << 24 });
  const styles = new Map([[",,0", 0]]), frames = [];
  let last = Array.from({ length: cols * rows }, () => [" ", 0]);
  await tmux("new-session", "-d", "-s", "d", "-x", `${cols}`, "-y", `${rows}`, `env COLORTERM=truecolor TZ=UTC ${bin} --demo --silent ${flags.join(" ")}`);
  const start = performance.now();
  if (keys) { await new Promise((r) => setTimeout(r, 60)); await tmux("send-keys", "-t", "d", keys); }
  for (let next = 0; next <= SECONDS * 1000; next += EVERY_MS) {
    await new Promise((r) => setTimeout(r, Math.max(0, start + next - performance.now())));
    const at = Math.round(performance.now() - start), now = cells((await tmux("capture-pane", "-e", "-p", "-t", "d")).stdout, cols, rows, styles);
    // Runs of changed cells in one style: position, style, text.
    const runs = [];
    for (let i = 0; i < now.length; i++) {
      if (now[i][0] === last[i][0] && now[i][1] === last[i][1]) continue;
      const r = runs.at(-1);
      if (r && r[0] + r[3] === i && r[1] === now[i][1] && i % cols) { r[2] += now[i][0]; r[3]++; } else runs.push([i, now[i][1], now[i][0], 1]);
    }
    if (runs.length) frames.push([at, runs.map((r) => r.slice(0, 3))]);
    last = now;
  }
  await tmux("kill-server");
  out(`public/replay/${name}.json`, { cols, rows, styles: [...styles.keys()].map((k) => k.split(",").map((v, i) => i === 2 ? +v : v)), frames });
  console.log(`${name}: ${frames.length} frames`);
}

const views = [["main", ""], ["tree", "t"], ["calm", "", "--no-gore"]];
await Promise.all(views.flatMap(([name, ...flags]) => [record(`${name}-wide`, 120, 34, ...flags), record(`${name}-narrow`, 58, 30, ...flags)]));

// The same fifteen seconds as `--json` tells them.
const lines = execFileSync(bin, ["--demo", "--json"], { encoding: "utf8" }).trim().split("\n").map((l) => JSON.parse(l));
const loop = (l) => l.sessions.find((s) => s.agent === "opencode");
out("src/data/demo.json", { burn: lines.map((l) => loop(l).burn_usd_per_min), wasted: lines.map((l) => loop(l).alerts.reduce((sum, a) => sum + a.wasted_usd, 0)), line: { ...lines[10], sessions: [loop(lines[10])] } });
