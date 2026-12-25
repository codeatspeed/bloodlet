// node --test npm/shim.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p, "package.json"), "utf8"));
const platform = `${process.platform}-${process.arch}`;

/** Installs the shim, with a stand-in binary when `script` is given, and runs it. */
function run(t, { script, mode = 0o755, args = [], prelude = "" }) {
  const dir = mkdtempSync(join(tmpdir(), "bloodlet-shim-"));
  t.after(() => rmSync(dir, { recursive: true }));
  const shim = join(dir, "node_modules/bloodlet/bin/bloodlet.js");
  mkdirSync(dirname(shim), { recursive: true });
  cpSync(join(here, "bloodlet/bin/bloodlet.js"), shim);
  if (script) {
    const bin = join(dir, `node_modules/@bloodlet/${platform}/bin/bloodlet`);
    mkdirSync(dirname(bin), { recursive: true });
    writeFileSync(bin, `#!/bin/sh\n${script}\n`);
    chmodSync(bin, mode);
  }
  writeFileSync(join(dir, "prelude.cjs"), prelude);
  const env = { ...process.env };
  delete env.BLOODLET_BINARY;
  return spawnSync(process.execPath, ["-r", join(dir, "prelude.cjs"), shim, ...args], { encoding: "utf8", env });
}
const pretend = (os, cpu) => `Object.defineProperty(process, "platform", { value: "${os}" }); Object.defineProperty(process, "arch", { value: "${cpu}" });`;

test("passes arguments, output and the exit status through", (t) => {
  const r = run(t, { script: 'printf "%s|" "$@"; exit 7', args: ["--plan", "a b", "--json"] });
  assert.equal(r.stdout, "--plan|a b|--json|");
  assert.equal(r.status, 7);
});
test("restores a lost executable bit", (t) => assert.equal(run(t, { script: "echo ran", mode: 0o644 }).stdout, "ran\n"));
test("names the missing package", (t) => {
  const r = run(t, {});
  assert.equal(r.status, 2);
  assert.match(r.stderr, new RegExp(`@bloodlet/${platform} is not installed`));
});
test("explains unsupported platforms", (t) => {
  assert.match(run(t, { prelude: pretend("win32", "arm64") }).stderr, /no binary for win32-arm64\. Supported: linux-x64.*win32-x64/);
  assert.match(run(t, { prelude: pretend("freebsd", "x64") }).stderr, /no binary for freebsd-x64/);
});
test("versions agree and every platform package is listed", () => {
  const root = read("bloodlet");
  const main = readFileSync(join(here, "../src/main.blood"), "utf8");
  assert.equal(main.match(/VERSION: str = "bloodlet (.*)"/)[1], root.version);
  for (const [name, version] of Object.entries(root.optionalDependencies)) {
    const p = read(name.replace("@bloodlet/", ""));
    assert.deepEqual([p.name, p.version, `${p.os}-${p.cpu}`], [name, version, name.replace("@bloodlet/", "")]);
    assert.equal(version, root.version);
  }
});
