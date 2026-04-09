#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

if [ ! -f ".venv/bin/activate" ]; then
  echo "Virtual environment not found. Run scripts/setup_freqai_env.sh first."
  exit 1
fi

source .venv/bin/activate

DAYS="${1:-30}"
freqtrade download-data \
  --config user_data/config.json \
  --timeframes 1m 5m \
  --days "${DAYS}"
