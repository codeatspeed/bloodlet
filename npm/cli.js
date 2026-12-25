#!/usr/bin/env node
"use strict";
// The `bloodlet` command: finds the binary for this computer and hands over to it. All of them are in
// this package, so there is nothing to download and no install script.
const { spawn } = require("node:child_process");
const { accessSync, chmodSync, constants, existsSync } = require("node:fs");
const { join } = require("node:path");

const SUPPORTED = ["linux-x64", "linux-arm64", "darwin-arm64", "darwin-x64", "win32-x64"];
const windows = process.platform === "win32";
let platform = `${process.platform}-${process.arch}`;
// Windows on ARM runs x64 programs.
if (platform === "win32-arm64") platform = "win32-x64";

function fail(message) {
  console.error(`bloodlet: ${message}`);
  process.exit(2);
}

if (!SUPPORTED.includes(platform)) fail(`no binary for ${platform}. Supported: ${SUPPORTED.join(", ")}.`);
const binary = join(__dirname, "bin", platform, windows ? "bloodlet.exe" : "bloodlet");
if (!existsSync(binary)) fail(`${binary} is missing. Reinstall with: npm install -g bloodlet`);
if (!windows) {
  try {
    accessSync(binary, constants.X_OK);
  } catch {
    // Some package managers drop the executable bit.
    try { chmodSync(binary, 0o755); } catch {}
  }
}

const args = process.argv.slice(2);
// Newer versions of Node.js can make way for the program, and give their memory back. It does not return.
let ready = !windows && typeof process.execve === "function";
if (ready) try { accessSync(binary, constants.X_OK); } catch { ready = false; }
if (ready) process.execve(binary, [binary, ...args], process.env);

const child = spawn(binary, args, { stdio: "inherit" });
child.on("error", (error) => fail(`cannot run ${binary}: ${error.message}`));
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
