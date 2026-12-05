#!/usr/bin/env bash
# Usage: ./scripts/agent/branch.sh [--dry-run] [--fetch] <branch-name>
# Creates (or switches to) a feature branch from main. Never pushes or force-updates.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

DEFAULT_BRANCH="main"
DRY_RUN=0
DO_FETCH=0
BRANCH_NAME=""

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --fetch) DO_FETCH=1 ;;
    -h|--help)
      echo "Usage: ./scripts/agent/branch.sh [--dry-run] [--fetch] <branch-name>"
      exit 0
      ;;
    -*)
      echo "ERROR: Unknown flag '$arg'" >&2
      exit 1
      ;;
    *)
      if [[ -n "$BRANCH_NAME" ]]; then
        echo "ERROR: Unexpected extra argument '$arg'" >&2
        exit 1
      fi
      BRANCH_NAME="$arg"
      ;;
  esac
done

if [[ -z "$BRANCH_NAME" ]]; then
  echo "Usage: ./scripts/agent/branch.sh [--dry-run] [--fetch] <branch-name>" >&2
  exit 1
fi

if [[ "$BRANCH_NAME" == "$DEFAULT_BRANCH" ]]; then
  echo "ERROR: Refusing to create/use default branch '$DEFAULT_BRANCH' as a feature branch." >&2
  exit 1
fi

if ! git check-ref-format "refs/heads/$BRANCH_NAME" >/dev/null 2>&1; then
  echo "ERROR: Invalid git branch name '$BRANCH_NAME'." >&2
  exit 1
fi

if ! git diff --quiet || ! git diff --cached --quiet; then
  echo "ERROR: Tracked files have uncommitted changes. Commit or stash them first." >&2
  exit 1
fi

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[dry-run] Would ensure '$DEFAULT_BRANCH' is checked out"
  if [[ "$DO_FETCH" -eq 1 ]]; then
    echo "[dry-run] Would run: git pull --ff-only origin $DEFAULT_BRANCH"
  fi
  if git show-ref --verify --quiet "refs/heads/$BRANCH_NAME"; then
    echo "[dry-run] Branch '$BRANCH_NAME' exists; would run: git checkout $BRANCH_NAME"
  else
    echo "[dry-run] Would run: git checkout -b $BRANCH_NAME"
  fi
  exit 0
fi

if git show-ref --verify --quiet "refs/heads/$BRANCH_NAME"; then
  git checkout "$BRANCH_NAME"
  exit 0
fi

git checkout "$DEFAULT_BRANCH"
if [[ "$DO_FETCH" -eq 1 ]]; then
  git pull --ff-only origin "$DEFAULT_BRANCH"
fi
git checkout -b "$BRANCH_NAME"
