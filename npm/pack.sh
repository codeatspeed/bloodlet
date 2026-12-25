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
npm pack --pack-destination "$out"
