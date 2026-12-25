#!/bin/sh
# Rebuilds the built-in price list from models.dev, with bloodlet itself:
#   scripts/prices.sh path/to/bloodlet
set -eu
cd "$(dirname "$0")/.."
list=$("$1" --update-prices --print)
[ -n "$list" ]
{
  printf '/// Made by scripts/prices.sh. Do not edit: change `pricing.blood`, or run it again.\n'
  printf 'namespace bloodlet\n\npub const PRICE_LIST: str = """\n%s\n"""\n' "$list"
} > src/prices.blood
