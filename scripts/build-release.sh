#!/bin/sh
# Builds release binaries into npm/bin/<platform>/.
#
#   scripts/build-release.sh [linux-x64] [linux-arm64] [darwin-arm64] [darwin-x64]
#
# With no arguments it builds all four; .github/workflows/windows.yml builds the one for Windows,
# which needs Microsoft's libraries. .github/workflows/release.yml runs both. `blood` and clang/lld 18 or later must be on PATH. On a Mac
# the darwin targets need only the Xcode command line tools, and use Apple's linker. Also set:
#   MUSL_X64     a musl sysroot for x86-64          (linux-x64)
#   MUSL_ARM64   a musl sysroot for arm64           (linux-arm64)
#   GCC_ARM64    the directory of aarch64 libgcc.a  (linux-arm64)
#   MACOS_SDK    a macOS SDK                        (darwin-*)
set -eu
cd "$(dirname "$0")/.."
root=$PWD
# Blood's default x86-64 baseline needs AVX2; `generic` runs on every x86-64 machine.
export BLOOD_CC="$root/scripts/link-cc.sh" BLOOD_CPU=generic
# macOS has no lld, and Apple's linker also signs what it links.
if [ "$(uname -s)" = Darwin ]; then darwin_ld=; else darwin_ld=-fuse-ld=lld; fi

for t in ${*:-linux-x64 linux-arm64 darwin-arm64 darwin-x64}; do
  # A source tree of its own, so targets can build at the same time.
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  cp -r src package.blood package.lock "$work"
  out="$root/npm/bin/$t/bloodlet"
  mkdir -p "$(dirname "$out")"
  cd "$work"
  case $t in
    linux-x64)
      BLOOD_MUSL_SYSROOT=$MUSL_X64 blood build --release --target x86_64-unknown-linux-musl -o "$out" ;;
    linux-arm64)
      BLOODLET_LINK_FLAGS="-B$GCC_ARM64 -L$GCC_ARM64" BLOOD_MUSL_SYSROOT=$MUSL_ARM64 \
        blood build --release --target aarch64-unknown-linux-musl -o "$out" ;;
    darwin-arm64)
      BLOODLET_LD=$darwin_ld BLOODLET_LINK_FLAGS="-isysroot $MACOS_SDK" \
        blood build --release --target aarch64-apple-darwin -o "$out" ;;
    darwin-x64)
      # `blood build` cannot link this target, so compile its IR with clang. On Intel Macs, plain
      # `fstat` and its kin are kept for old programs and fill in another struct: name the current ones.
      # Its parts refer to one another in ways only full LTO can resolve.
      blood build --release --target x86_64-apple-darwin --emit ir -o ir
      find ir -name '*.ll' -exec sed -E -i.orig -e 's/@(stat|lstat|fstat|fstatat)\(/@"\\01_\1$INODE64"(/g' {} +
      find ir -name '*.ll' -print | xargs -P "$(getconf _NPROCESSORS_ONLN)" -I{} \
        clang --target=x86_64-apple-macosx15 -Wno-override-module -flto=full -O2 -march=x86-64-v2 -c -x ir {} -o {}.o
      find ir -name '*.o' >objects
      clang --target=x86_64-apple-macosx15 -isysroot "$MACOS_SDK" $darwin_ld -flto=full -O2 -Wl,-dead_strip -Wl,-x @objects -o "$out" ;;
    *) echo "unknown target: $t" >&2; exit 2 ;;
  esac
  cd "$root"
  rm -rf "$work"
  chmod +x "$out"
  echo "$t: $(wc -c <"$out") bytes"
done
