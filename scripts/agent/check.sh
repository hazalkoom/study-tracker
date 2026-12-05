#!/usr/bin/env bash
# Usage: ./scripts/agent/check.sh
# Runs auto-discovered syntax, lint, data-load, and non-benchmark pytest checks.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/cultivar-mpl}"
mkdir -p "$MPLCONFIGDIR"

echo "==> Python syntax check (py_compile)"
mapfile -t PY_FILES < <(git ls-files --cached --others --exclude-standard '*.py')
if [[ ${#PY_FILES[@]} -gt 0 ]]; then
  python3 -m py_compile "${PY_FILES[@]}"
fi

if command -v ruff >/dev/null 2>&1; then
  echo "==> Python lint check (ruff)"
  ruff check .
else
  echo "WARN: ruff not installed; skipping ruff check."
fi

if command -v node >/dev/null 2>&1; then
  echo "==> JS syntax check (node --check)"
  mapfile -t JS_FILES < <(git ls-files --cached --others --exclude-standard '*.js')
  for f in "${JS_FILES[@]}"; do
    node --check "$f"
  done
else
  echo "WARN: node not installed; skipping JS syntax check."
fi

echo "==> Shell syntax check (bash -n)"
mapfile -t SH_FILES < <(git ls-files --cached --others --exclude-standard '*.sh')
for f in "${SH_FILES[@]}"; do
  bash -n "$f"
done

echo "==> Tech tree YAML load check"
python3 -c "import industrial_core as ic; t = ic.load_tree(); assert isinstance(t, dict) and 'nodes' in t, 'Invalid tech_tree.yaml'; print(f'tech_tree.yaml OK ({len(t[\"nodes\"])} nodes)')"

if command -v pytest >/dev/null 2>&1 && [[ -d tests ]]; then
  echo "==> Running pytest (non-benchmark)"
  pytest -m "not benchmark"
else
  echo "==> Flask test_client smoke check"
  python3 -c "
import server
client = server.app.test_client()
r1 = client.get('/api/version')
assert r1.status_code == 200, f'/api/version returned {r1.status_code}'
data = r1.get_json()
assert isinstance(data, dict) and 'version' in data, f'Unexpected /api/version payload: {data}'
r2 = client.get('/')
assert r2.status_code == 200, f'/ returned {r2.status_code}'
print(f'Flask smoke OK (version={data[\"version\"]})')
"
fi

echo "All checks passed."
