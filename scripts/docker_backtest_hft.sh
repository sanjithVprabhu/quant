#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

TIMERANGE="${1:-20260301-20260407}"
docker run --rm \
  -v "${ROOT_DIR}/user_data:/freqtrade/user_data" \
  freqtradeorg/freqtrade:stable_freqai \
  backtesting \
  --strategy MyAI_HFT_Strategy \
  --config /freqtrade/user_data/config.json \
  --timerange "${TIMERANGE}" \
  --freqaimodel LightGBMRegressor
