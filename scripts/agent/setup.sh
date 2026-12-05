#!/usr/bin/env bash
# Usage: ./scripts/agent/setup.sh
# Idempotently verifies (and installs if missing) Python dependencies for Cultivar,
# and checks whether node is available for JS syntax checks.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done

if [[ -z "$PY" ]]; then
  echo "ERROR: python3/python not found in PATH." >&2
  exit 1
fi

pip_install() {
  local err
  if err="$("$PY" -m pip install --user -q "$@" 2>&1)"; then
    return 0
  fi
  if echo "$err" | grep -qi "externally-managed-environment"; then
    "$PY" -m pip install --user --break-system-packages -q "$@"
    return $?
  fi
  echo "$err" >&2
  return 1
}

export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/cultivar-mpl}"
mkdir -p "$MPLCONFIGDIR"

check_or_install() {
  local import_name="$1"
  shift
  if "$PY" -c "import ${import_name}" >/dev/null 2>&1; then
    echo "OK: python module '$import_name'"
  else
    echo "Installing missing dependency ($*)..."
    pip_install "$@"
    "$PY" -c "import ${import_name}" >/dev/null 2>&1
    echo "Installed: python module '$import_name'"
  fi
}

check_or_install flask flask
check_or_install sklearn scikit-learn numpy
check_or_install matplotlib matplotlib seaborn
check_or_install seaborn matplotlib seaborn
check_or_install PIL pillow
check_or_install yaml pyyaml
check_or_install webview pywebview

if command -v node >/dev/null 2>&1; then
  echo "OK: node ($(node --version))"
else
  echo "WARN: node not found; JS syntax checks in check.sh will be skipped."
fi

echo "Setup check complete."
