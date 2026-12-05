#!/usr/bin/env bash
# Usage: ./scripts/agent/check.sh
# Runs syntax, data-load, and Flask smoke checks (and pytest if tests exist).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/cultivar-mpl}"
mkdir -p "$MPLCONFIGDIR"

echo "==> Python syntax check (py_compile)"
python3 -m py_compile server.py desktop.py industrial_core.py industrial_routes.py

if command -v node >/dev/null 2>&1; then
  echo "==> JS syntax check (node --check)"
  node --check app.js
  node --check industrial.js
  node --check stockmarket.js
else
  echo "WARN: node not installed; skipping JS syntax check."
fi

echo "==> Tech tree YAML load check"
python3 -c "import industrial_core as ic; t = ic.load_tree(); assert isinstance(t, dict) and 'nodes' in t, 'Invalid tech_tree.yaml'; print(f'tech_tree.yaml OK ({len(t[\"nodes\"])} nodes)')"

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

if [[ -d tests ]] || compgen -G "test_*.py" >/dev/null || compgen -G "*_test.py" >/dev/null; then
  if command -v pytest >/dev/null 2>&1; then
    echo "==> Running pytest"
    pytest
  else
    echo "WARN: test files found but pytest is not installed."
  fi
else
  echo "==> No pytest test files present; skipping pytest."
fi

echo "All checks passed."
