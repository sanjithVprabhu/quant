#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

MODE="${1:---paper}"
CONFIG_ARGS=(--config /freqtrade/user_data/config.json)

if [ -f "${ROOT_DIR}/user_data/config.private.json" ]; then
  if rg -q "REPLACE_WITH_" "${ROOT_DIR}/user_data/config.private.json"; then
    echo "Ignoring user_data/config.private.json because it still has placeholder values."
  else
    CONFIG_ARGS+=(--config /freqtrade/user_data/config.private.json)
  fi
fi

EXTRA_ARGS=()
DB_URL="sqlite:///user_data/tradesv3.dryrun.sqlite"
case "${MODE}" in
  --paper)
    EXTRA_ARGS+=(--dry-run)
    ;;
  --live)
    DB_URL="sqlite:///user_data/tradesv3.sqlite"
    if [ "${FT_CONFIRM_LIVE:-}" != "I_UNDERSTAND_LIVE_TRADING" ]; then
      echo "Refusing live mode."
      echo "Set FT_CONFIRM_LIVE=I_UNDERSTAND_LIVE_TRADING and rerun with --live."
      exit 1
    fi
    ;;
  *)
    echo "Unknown mode: ${MODE}"
    echo "Usage: $0 [--paper|--live]"
    exit 1
    ;;
esac

TTY_ARGS=()
if [ -t 0 ] && [ -t 1 ]; then
  TTY_ARGS=(-it)
fi

PORT_ARGS=()
if [ "${FT_ENABLE_UI:-0}" = "1" ]; then
  PORT_ARGS=(-p "${FT_UI_BIND:-127.0.0.1}:${FT_UI_PORT:-8080}:8080")
  echo "UI/API expected on http://${FT_UI_BIND:-127.0.0.1}:${FT_UI_PORT:-8080}"
fi

docker run --rm "${TTY_ARGS[@]}" \
  "${PORT_ARGS[@]}" \
  -v "${ROOT_DIR}/user_data:/freqtrade/user_data" \
  freqtradeorg/freqtrade:stable_freqai \
  trade \
  --strategy MyAI_HFT_Strategy \
  "${CONFIG_ARGS[@]}" \
  --db-url "${DB_URL}" \
  "${EXTRA_ARGS[@]}" \
  --freqaimodel LightGBMRegressor
