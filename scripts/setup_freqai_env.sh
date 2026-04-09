#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

pick_python() {
  for py in python3.13 python3.12 python3.11 python3; do
    if command -v "${py}" >/dev/null 2>&1; then
      echo "${py}"
      return
    fi
  done
  return 1
}

PYTHON_BIN="${PYTHON_BIN:-$(pick_python)}"
echo "Using ${PYTHON_BIN}"

if [ ! -f ".venv/bin/activate" ]; then
  rm -rf .venv
  if ! "${PYTHON_BIN}" -m venv .venv; then
    echo "python -m venv failed, trying virtualenv fallback..."
    python3 -m virtualenv -p "${PYTHON_BIN}" .venv
  fi
fi

source .venv/bin/activate
python -m pip install --upgrade pip wheel setuptools
pip install --upgrade -r requirements-freqai.txt
pip install --upgrade pandas-ta
pip install -e .

echo
echo "Environment is ready."
echo "Activate with: source .venv/bin/activate"
