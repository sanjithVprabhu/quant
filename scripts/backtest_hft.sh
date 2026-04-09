#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

if [ ! -f ".venv/bin/activate" ]; then
  echo "Virtual environment not found. Run scripts/setup_freqai_env.sh first."
  exit 1
fi

source .venv/bin/activate

TIMERANGE="${1:-20250101-20260401}"
freqtrade backtesting \
  --strategy MyAI_HFT_Strategy \
  --config user_data/config.json \
  --timerange "${TIMERANGE}" \
  --freqaimodel LightGBMRegressor
