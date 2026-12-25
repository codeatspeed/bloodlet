// node --test npm/test.mjs : the launcher with a stand-in for the binary, and that the version is the same everywhere.
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => readFileSync(join(here, p), "utf8");
const pretend = (os, cpu) => `Object.defineProperty(process, "platform", { value: "${os}" }); Object.defineProperty(process, "arch", { value: "${cpu}" });`;
// With and without the way in which Node.js makes room for the program.
const WAYS = { "in place of Node.js": "", "beside Node.js": "process.execve = undefined;" };

/** Installs the launcher, with a stand-in binary when `script` is given, and runs it. */
function run(t, { script, mode = 0o755, args = [], prelude = "" }) {
  const dir = mkdtempSync(join(tmpdir(), "bloodlet-npm-"));
  t.after(() => rmSync(dir, { recursive: true }));
  cpSync(join(here, "cli.js"), join(dir, "cli.js"));
  if (script) {
    const bin = join(dir, "bin", `${process.platform}-${process.arch}`);
    mkdirSync(bin, { recursive: true });
    writeFileSync(join(bin, "bloodlet"), `#!/bin/sh\n${script}\n`, { mode });
  }
  writeFileSync(join(dir, "prelude.cjs"), prelude);
  return spawnSync(process.execPath, ["-r", join(dir, "prelude.cjs"), join(dir, "cli.js"), ...args], { encoding: "utf8" });
}

const skip = process.platform === "win32" && "the stand-in is a shell script";
for (const [way, prelude] of Object.entries(WAYS)) {
  test(`${way}: arguments, output and the exit status pass through`, { skip }, (t) => {
    const r = run(t, { script: 'printf "%s|" "$@"; exit 7', args: ["--agent", "a b", "--json"], prelude });
    assert.deepEqual([r.stdout, r.stderr, r.status], ["--agent|a b|--json|", "", 7]);
  });
  test(`${way}: a lost executable bit is restored`, { skip }, (t) => assert.equal(run(t, { script: "echo ran", mode: 0o644, prelude }).stdout, "ran\n"));
  test(`${way}: a signal ends both`, { skip }, (t) => assert.equal(run(t, { script: "kill -TERM $$", prelude }).signal, "SIGTERM"));
}
test("a missing binary and an unsupported computer are explained", (t) => {
  const r = run(t, {});
  assert.equal(r.status, 2);
  assert.match(r.stderr, /is missing\. Reinstall with/);
  assert.match(run(t, { prelude: pretend("win32", "arm64") }).stderr, /win32-x64.bloodlet\.exe is missing/);
  assert.match(run(t, { prelude: pretend("freebsd", "x64") }).stderr, /no binary for freebsd-x64\. Supported: linux-x64/);
});
test("the version is the same everywhere", () => {
  const { version } = JSON.parse(read("package.json"));
  assert.equal(read("../src/main.blood").match(/VERSION: str = "bloodlet (.*)"/)[1], version);
  assert.equal(read("../package.blood").match(/version: "(.*)"/)[1], version);
  assert.equal(read("../src/ui/tsp.blood").match(/\\"ver\\":\\"(.*?)\\"/)[1], version);
});
