#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

DAYS="${1:-30}"
docker run --rm \
  -v "${ROOT_DIR}/user_data:/freqtrade/user_data" \
  freqtradeorg/freqtrade:stable_freqai \
  download-data \
  --config /freqtrade/user_data/config.json \
  --timeframes 1m 5m \
  --days "${DAYS}" \
  --prepend
