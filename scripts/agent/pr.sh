#!/usr/bin/env bash
# Usage: ./scripts/agent/pr.sh [--dry-run]
# Pushes the current feature branch to origin (never force, refuses default branch)
# and opens a pull request via gh pr create --fill.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

DEFAULT_BRANCH="main"
DRY_RUN=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    -h|--help)
      echo "Usage: ./scripts/agent/pr.sh [--dry-run]"
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument '$arg'" >&2
      exit 1
      ;;
  esac
done

CURRENT_BRANCH="$(git symbolic-ref --short HEAD 2>/dev/null || true)"
if [[ -z "$CURRENT_BRANCH" ]]; then
  echo "ERROR: Detached HEAD. Checkout a feature branch before opening a PR." >&2
  exit 1
fi

if [[ "$CURRENT_BRANCH" == "$DEFAULT_BRANCH" ]]; then
  echo "ERROR: Refusing to push or open a PR from default branch '$DEFAULT_BRANCH'." >&2
  exit 1
fi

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

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[dry-run] Would run: git push -u origin $CURRENT_BRANCH"
  echo "[dry-run] Would run: gh pr create -R $REPO_SLUG --fill"
  exit 0
fi

git push -u origin "$CURRENT_BRANCH"
gh pr create -R "$REPO_SLUG" --fill
