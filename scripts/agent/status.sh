#!/usr/bin/env bash
# Usage: ./scripts/agent/status.sh
# Prints git branch, remotes, ahead/behind vs origin/main, working tree status, and recent commits.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

DEFAULT_BRANCH="main"
CURRENT_BRANCH="$(git symbolic-ref --short HEAD 2>/dev/null || echo 'DETACHED')"

echo "Current branch : $CURRENT_BRANCH"
echo "Default branch : $DEFAULT_BRANCH"
echo ""
echo "==> Remotes"
git remote -v
echo ""

if git rev-parse --verify "origin/$DEFAULT_BRANCH" >/dev/null 2>&1; then
  COUNTS="$(git rev-list --left-right --count "origin/$DEFAULT_BRANCH...HEAD")"
  BEHIND="$(echo "$COUNTS" | awk '{print $1}')"
  AHEAD="$(echo "$COUNTS" | awk '{print $2}')"
  echo "==> Ahead/Behind vs origin/$DEFAULT_BRANCH: +$AHEAD / -$BEHIND"
  echo ""
fi

echo "==> Working tree (git status -sb)"
git status -sb
echo ""

echo "==> Recent commits"
git log -n 5 --oneline --decorate

if [[ -d .github/workflows ]] && command -v gh >/dev/null 2>&1; then
  ORIGIN_URL="$(git remote get-url origin 2>/dev/null || true)"
  REPO_SLUG="$(echo "$ORIGIN_URL" | sed -E 's#(git@github\.com:|https://github\.com/)##; s#\.git$##')"
  if [[ -n "$REPO_SLUG" ]]; then
    echo ""
    echo "==> Latest GitHub Actions runs ($REPO_SLUG)"
    gh run list -R "$REPO_SLUG" --limit 3 || true
  fi
fi
