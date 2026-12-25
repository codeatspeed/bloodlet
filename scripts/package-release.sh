#!/bin/sh
# Packs the binaries that build-release.sh and the Windows workflow made into the archives of a GitHub release, with checksums.
#
#   scripts/package-release.sh <directory>
set -eu
[ $# -eq 1 ] || { sed -n 2,4p "$0"; exit 2; }
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$1"
cd "$1"
root=$root python3 - <<'PY'
import os, subprocess, time, zipfile
root = os.environ["root"]
when = time.gmtime(int(subprocess.check_output(["git", "-C", root, "log", "-1", "--format=%ct"])))[:6]
# Only a stale or hand-made build still needs the DLL that Windows doesn't have.
assert b"VCRUNTIME140" not in open(f"{root}/npm/bin/win32-x64/bloodlet.exe", "rb").read(), "bloodlet.exe is not from .github/workflows/windows.yml"
with zipfile.ZipFile("bloodlet-windows-x64.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name, path in [("LICENSE", "LICENSE"), ("bloodlet.exe", "npm/bin/win32-x64/bloodlet.exe")]:
        z.writestr(zipfile.ZipInfo(name, when), open(f"{root}/{path}", "rb").read(), zipfile.ZIP_DEFLATED)
PY
for t in linux-x64 linux-arm64 darwin-arm64 darwin-x64; do
  tar --owner=0 --group=0 --sort=name --mtime="@$(git -C "$root" log -1 --format=%ct)" -C "$root" -cf - LICENSE -C "npm/bin/$t" bloodlet | gzip -n9 >"bloodlet-$t.tar.gz"
done
sha256sum bloodlet-*.tar.gz bloodlet-*.zip >SHA256SUMS
cat SHA256SUMS
