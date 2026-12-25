#!/bin/sh
# Checks that npm/bin has every binary and packs the npm package: npm/pack.sh <directory>
set -eu
out=$(cd "${1:?usage: pack.sh <directory>}" && pwd)
cd "$(dirname "$0")"
for t in linux-x64 linux-arm64 darwin-arm64 darwin-x64 win32-x64; do
  f=bin/$t/bloodlet
  if [ $t = win32-x64 ]; then f=$f.exe; fi
  [ -s "$f" ] || { echo "$f is missing" >&2; exit 1; }
  chmod 755 "$f"
done
# Nothing that is published may name the computer it was built on.
if grep -rlaE '/Users/[a-z]|/home/[a-z]|C:\\Users\\[a-z]' bin; then echo "these files name a home folder" >&2; exit 1; fi
# npmjs.com shows the README of the repository, with its links and pictures pointing there, at this version.
node - <<'JS'
const { readFileSync, writeFileSync } = require("fs"), { version } = require("./package.json");
const at = "codeatspeed/bloodlet", raw = `https://raw.githubusercontent.com/${at}/v${version}/`, page = `https://github.com/${at}/blob/v${version}/`;
const to = (path) => (/^(https?:|#)/.test(path) ? path : (/\.(gif|png|svg)$/.test(path) ? raw : page) + path);
writeFileSync("README.md", readFileSync("../README.md", "utf8")
  .replace(/^ *<\/?picture>\n|^ *<source .*\n/gm, "")
  .replace(/\]\(([^)\s]+)\)/g, (_, path) => `](${to(path)})`)
  .replace(/(src|href)="([^"]+)"/g, (_, name, path) => `${name}="${to(path)}"`));
JS
npm pack --pack-destination "$out"
