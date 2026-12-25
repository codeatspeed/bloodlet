#!/usr/bin/env node
"use strict";
// Finds the binary npm installed for this platform and hands over to it.
const { spawn } = require("node:child_process");
const { chmodSync } = require("node:fs");

const SUPPORTED = ["linux-x64", "linux-arm64", "darwin-arm64", "darwin-x64"];
const platform = `${process.platform}-${process.arch}`;

function fail(message) {
  console.error(`bloodlet: ${message}`);
  process.exit(2);
}

function findBinary() {
  if (process.env.BLOODLET_BINARY) return process.env.BLOODLET_BINARY;
  if (!SUPPORTED.includes(platform)) {
    const hint = process.platform === "win32" ? " On Windows, run it inside WSL with --wsl-win." : "";
    fail(`no binary for ${platform}. Supported: ${SUPPORTED.join(", ")}.${hint}`);
  }
  try {
    return require.resolve(`@bloodlet/${platform}/bin/bloodlet`);
  } catch {
    fail(
      `the package @bloodlet/${platform} is not installed.\n` +
        "npm skips it when optional dependencies are off, or when node_modules came from another platform.\n" +
        "Reinstall with: npm install -g bloodlet --include=optional",
    );
  }
}

const binary = findBinary();

function run(mayFix) {
  const child = spawn(binary, process.argv.slice(2), { stdio: "inherit" });
  child.on("error", (error) => {
    if (mayFix && error.code === "EACCES") {
      // Some package managers drop the executable bit.
      try {
        chmodSync(binary, 0o755);
        return run(false);
      } catch {}
    }
    fail(`cannot run ${binary}: ${error.message}`);
  });
  // The binary restores the terminal itself, so let it finish: Ctrl-C reaches it directly, and a
  // signal sent only to this process is passed on.
  const pass = (signal) => child.kill(signal);
  process.on("SIGINT", () => {});
  process.on("SIGTERM", pass);
  process.on("SIGHUP", pass);
  child.on("exit", (code, signal) => {
    if (signal) {
      process.removeAllListeners(signal);
      process.kill(process.pid, signal);
    } else process.exit(code ?? 2);
  });
}
run(true);
