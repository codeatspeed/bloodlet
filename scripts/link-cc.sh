#!/bin/sh
# clang, linking with lld and any BLOODLET_LINK_FLAGS. Blood runs it through BLOOD_CC, which takes
# a program and no arguments. BLOODLET_LD names another linker flag; empty means clang's own choice.
for a in "$@"; do
  case $a in -E | --version | -dumpmachine | -c | -S) exec clang "$@" ;; esac
done
ld=${BLOODLET_LD--fuse-ld=lld}
# shellcheck disable=SC2086 # the flags are meant to split
exec clang $ld ${BLOODLET_LINK_FLAGS:-} "$@"
