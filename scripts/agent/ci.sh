#!/usr/bin/env bash
# Usage: ./scripts/agent/ci.sh
# Lists recent GitHub Actions runs on origin and prints failed logs if the latest run failed.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

if ! command -v gh >/dev/null 2>&1; then
  echo "ERROR: gh CLI is not installed." >&2
  exit 1
fi

ORIGIN_URL="$(git remote get-url origin 2>/dev/null || true)"
REPO_SLUG="$(echo "$ORIGIN_URL" | sed -E 's#(git@github\.com:|https://github\.com/)##; s#\.git$##')"
if [[ -z "$REPO_SLUG" ]]; then
  echo "ERROR: Could not determine GitHub owner/repo from 'origin' remote ($ORIGIN_URL)." >&2
  exit 1
fi

echo "==> Recent GitHub Actions runs ($REPO_SLUG)"
gh run list -R "$REPO_SLUG" --limit 5

LATEST_FAIL_ID="$(gh run list -R "$REPO_SLUG" --limit 1 --json databaseId,conclusion --jq '.[0] | select(.conclusion == "failure") | .databaseId' 2>/dev/null || true)"
if [[ -n "$LATEST_FAIL_ID" ]]; then
  echo ""
  echo "==> Latest run ($LATEST_FAIL_ID) failed; showing failed logs:"
  gh run view "$LATEST_FAIL_ID" -R "$REPO_SLUG" --log-failed
fi
