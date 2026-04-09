#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

CONFIG_ARGS=(--config /freqtrade/user_data/config.json)
if [ -f "${ROOT_DIR}/user_data/config.private.json" ]; then
  if rg -q "REPLACE_WITH_" "${ROOT_DIR}/user_data/config.private.json"; then
    echo "Ignoring user_data/config.private.json because it still has placeholder values."
  else
    CONFIG_ARGS+=(--config /freqtrade/user_data/config.private.json)
  fi
fi

TTY_ARGS=()
if [ -t 0 ] && [ -t 1 ]; then
  TTY_ARGS=(-it)
fi

docker run --rm "${TTY_ARGS[@]}" \
  -v "${ROOT_DIR}/user_data:/freqtrade/user_data" \
  freqtradeorg/freqtrade:stable_freqai \
  trade \
  --strategy MyAI_HFT_Strategy \
  "${CONFIG_ARGS[@]}" \
  --db-url sqlite:///user_data/tradesv3.dryrun.sqlite \
  --dry-run \
  --freqaimodel LightGBMRegressor
