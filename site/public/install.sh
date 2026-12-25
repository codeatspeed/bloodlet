#!/bin/sh
# Installs the bloodlet binary for this machine from its GitHub release.
#
#   curl -fsSL https://codeatspeed.github.io/bloodlet/install.sh | sh
#
# It downloads one archive and the release's checksums, compares them, and puts one file into
# ~/.local/bin. It asks for no password and changes nothing else. Two variables change what it does:
#   BLOODLET_DIR       where to put the binary, instead of ~/.local/bin
#   BLOODLET_VERSION   a release such as v0.1.0, instead of the latest
# To uninstall, delete that file.
set -eu

fail() { echo "bloodlet: $*" >&2; exit 1; }

# Everything is in a function, so that a download cut short runs nothing.
main() {
  case "$(uname -s)" in
    Linux) os=linux ;;
    Darwin) os=darwin ;;
    *) fail "there is no build for $(uname -s). On Windows, see https://codeatspeed.github.io/bloodlet/" ;;
  esac
  case "$(uname -m)" in
    x86_64 | amd64) cpu=x64 ;;
    arm64 | aarch64) cpu=arm64 ;;
    *) fail "there is no build for $(uname -m) processors." ;;
  esac
  if [ "$os" = darwin ]; then
    # A shell running under Rosetta says x86_64 on Apple silicon.
    [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" != 1 ] || cpu=arm64
    [ "$(sw_vers -productVersion | cut -d. -f1)" -ge 15 ] || fail "it needs macOS 15 or later."
  fi

  releases=https://github.com/codeatspeed/bloodlet/releases
  if [ -n "${BLOODLET_VERSION:-}" ]; then from=$releases/download/$BLOODLET_VERSION; else from=$releases/latest/download; fi
  archive=bloodlet-$os-$cpu.tar.gz
  dir=${BLOODLET_DIR:-$HOME/.local/bin}

  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  for file in "$archive" SHA256SUMS; do
    curl -fsSL --proto '=https' --retry 3 -o "$tmp/$file" "$from/$file" || fail "cannot download $from/$file"
  done
  want=$(awk -v f="$archive" '$2 == f {print $1}' "$tmp/SHA256SUMS")
  if command -v sha256sum >/dev/null 2>&1; then got=$(sha256sum "$tmp/$archive"); else got=$(shasum -a 256 "$tmp/$archive"); fi
  [ -n "$want" ] && [ "$want" = "${got%% *}" ] || fail "the checksum of $archive is wrong. Nothing was installed."

  tar -xzf "$tmp/$archive" -C "$tmp" bloodlet
  version=$("$tmp/bloodlet" --version) || fail "the binary does not run on this machine. Nothing was installed."
  mkdir -p "$dir"
  # Moved into place, so that replacing a running copy is safe.
  cp "$tmp/bloodlet" "$dir/.bloodlet.new"
  chmod 755 "$dir/.bloodlet.new"
  mv -f "$dir/.bloodlet.new" "$dir/bloodlet"

  echo "Installed $version as $dir/bloodlet"
  case ":$PATH:" in
    *":$dir:"*) echo "Try it: bloodlet --demo" ;;
    *) echo "$dir is not on your PATH yet. Add this line to your shell's profile:"; echo "  export PATH=\"$dir:\$PATH\"" ;;
  esac
}

main
