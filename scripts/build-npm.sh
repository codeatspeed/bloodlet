#!/bin/sh
# Builds release binaries into npm/<platform>/bin/.
#
#   scripts/build-npm.sh [linux-x64] [darwin-arm64] [darwin-x64]
#
# With no arguments it builds linux-x64. `blood`, clang and lld 18 or later must be on PATH; a Mac
# needs only the Xcode command line tools besides `blood`. Also set:
#   BLOOD_MUSL_SYSROOT  a musl sysroot for x86-64, with usr/include and usr/lib  (linux-x64)
#   MACOS_SDK           a macOS SDK                                              (darwin-*)
set -eu
cd "$(dirname "$0")/.."
root=$PWD
# Blood's default x86-64 baseline needs AVX2; `generic` runs on every x86-64 machine.
export BLOOD_CC="$root/scripts/link-cc.sh" BLOOD_CPU=generic
if [ "$(uname -s)" = Darwin ]; then export BLOODLET_LD=; fi

for t in ${*:-linux-x64}; do
  case $t in
    linux-x64) triple=x86_64-unknown-linux-musl; : "${BLOOD_MUSL_SYSROOT:?set it to a musl sysroot}" ;;
    darwin-arm64) triple=aarch64-apple-darwin; export BLOODLET_LINK_FLAGS="-isysroot ${MACOS_SDK:?set it to a macOS SDK}" ;;
    darwin-x64) triple=x86_64-apple-darwin; export BLOODLET_LINK_FLAGS="-isysroot ${MACOS_SDK:?set it to a macOS SDK}" ;;
    *) echo "unknown platform: $t" >&2; exit 2 ;;
  esac
  # A tree of its own, so that the build disturbs neither the checkout nor another build.
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  cp -r src package.blood package.lock "$work"
  out="$root/npm/$t/bin/bloodlet"
  mkdir -p "$(dirname "$out")"
  (cd "$work" && blood build --release --target "$triple" -o "$out")
  # Linux binaries come out stripped unless --symbols is given; make sure of it.
  if [ "$t" = linux-x64 ] && command -v llvm-strip >/dev/null; then llvm-strip "$out"; fi
  rm -rf "$work"
  chmod +x "$out"
  echo "$t: $(wc -c <"$out") bytes"
done
