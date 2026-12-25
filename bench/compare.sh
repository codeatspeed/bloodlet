#!/bin/sh
# Installs the tools bench/compare.py compares with, at fixed versions, for Linux x64:
#   bench/compare.sh <empty directory>
set -eu
cd "${1:?usage: compare.sh <directory>}"
echo '{"private":true}' >package.json
npm install --ignore-scripts --no-audit --no-fund ccusage@20.1.4 tokscale@4.27.2 codeburn@0.9.29 toktrack@2.23.0
python3 -m venv py
py/bin/pip install --quiet claude-monitor==4.0.2 pyte
curl -fsSL https://github.com/Piebald-AI/splitrail/releases/download/v3.13.3/splitrail-v3.13.3-x86_64-unknown-linux-musl.tar.gz | tar -xzf -
ln -sf splitrail-*/splitrail splitrail
