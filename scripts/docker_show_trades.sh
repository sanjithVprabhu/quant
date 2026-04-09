#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

MODE="${1:---paper}"
DB_URL="sqlite:///user_data/tradesv3.dryrun.sqlite"

if [ "${MODE}" = "--live" ]; then
  DB_URL="sqlite:///user_data/tradesv3.sqlite"
fi

docker run --rm \
  -v "${ROOT_DIR}/user_data:/freqtrade/user_data" \
  freqtradeorg/freqtrade:stable_freqai \
  show-trades \
  --db-url "${DB_URL}"
