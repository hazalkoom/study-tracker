# Agent Notes

Append-only engineering log for AI sessions working on Cultivar (`study-tracker`).

## How to Update
- Append new entries at the bottom under a dated heading (`## YYYY-MM-DD — <short topic>`).
- Never rewrite or delete past entries; if a decision changes, add a new dated entry noting what superseded it.
- Group each entry into **Decisions**, **Dead Ends / Gotchas**, and **Open Questions** as applicable.

---

## 2026-12-05 — Initial Repository Onboarding

### Decisions
- Created `AGENTS.md` and helper scripts in `scripts/agent/` (`setup.sh`, `check.sh`, `status.sh`, `branch.sh`, `pr.sh`) without modifying any application code.
- Omitted `scripts/agent/ci.sh` (no `.github/workflows/` exist yet) and `scripts/agent/run.sh` (`./start.sh` and `python3 server.py` already cover launching).
- `check.sh` runs `py_compile`, `node --check`, `industrial_core.load_tree()` (`tech_tree.yaml` — 209 nodes), Flask `test_client()` smoke checks (`/api/version`, `/`), and `pytest` if test files are added later.

### Dead Ends / Gotchas
- `gh run list` without `-R` fails with `No default remote repository has been set` because both `origin` (`hazalkoom/study-tracker`) and `upstream` (`kiribunshin/study-tracker`) remotes exist. `pr.sh` and `status.sh` derive the `owner/repo` slug from `origin` and pass `-R` explicitly.
- Importing `matplotlib`/`seaborn` in a sandboxed/headless environment warns if `~/.config/matplotlib` is not writable; `setup.sh` and `check.sh` export `MPLCONFIGDIR=/tmp/cultivar-mpl`.
- `industrial_core.py` uses `load_tree()` (not `load_catalogs()`) to parse `tech_tree.yaml`.
- No `.gitignore` exists yet, so `saves/`, `cultivar.log`, and `__pycache__/` show as untracked in `git status`.
- `GITHUB_REPO = "kiribunshin/study-tracker"` in `server.py` still points to the upstream repository.

### Open Questions
- Added `.gitignore` on branch `chore/onboarding-and-gitignore` to ignore `saves/`, `cultivar.log`, `cultivar_error.log`, `__pycache__/`, and local test/lint caches.
- Should we run `gh repo set-default hazalkoom/study-tracker`?
- Should `GITHUB_REPO` in `server.py` be updated to `hazalkoom/study-tracker` or kept pointing to upstream?
- Should we add `ruff` / `pytest` and a GitHub Actions workflow in `.github/workflows/`?
- Should these onboarding files (`AGENTS.md`, `scripts/agent/`, `docs/agent/NOTES.md`) be committed on a new feature branch?

## 2026-12-05 — Refactor-Proof GitHub Actions CI Baseline

### Decisions
- Added `requirements.txt` (headless CI runtime deps), `requirements-dev.txt`, and `pyproject.toml` as the single source of truth for `pytest`, `coverage`, `ruff` (`E9`, `F` bug-catching rules), and `bandit`.
- Added contract-level smoke tests (`tests/test_smoke.py`), pure-Python simulation tests (`tests/test_industrial_core.py`), and performance benchmarks (`tests/test_benchmarks.py`) with isolated `tmp_path` `SAVES_DIR` (`tests/conftest.py`).
- Added `.github/workflows/ci.yml` (4 parallel jobs: `lint-and-syntax`, `test-and-coverage`, `security`, `benchmark`), `.github/workflows/codeql.yml`, `.github/dependabot.yml`, and `scripts/agent/ci.sh`.
- Upgraded `scripts/agent/check.sh` to auto-discover tracked/unignored `*.py`, `*.js`, and `*.sh` files so refactoring never breaks CI or local checks.

## 2026-12-07 — Modularization & Quality Guardrails (PRs #3–#16)

### Summary
- Hardened updater against Zip Slip & non-HTTPS URLs, and fixed `save_dir(profile)` path containment (`cultivar/storage.py`) so CodeQL `py/path-injection` passes cleanly.
- Cached `industrial_core.load_tree()` (253ms → 0.04ms), added mtime+size JSON text cache in `cultivar/storage.py`, dropped `scikit-learn` in favor of pure NumPy OLS/kNN, throttled frontend scroll parallax, and paused hidden canvas FX.
- Extracted `cultivar/catalogs/`, `cultivar/storage.py`, `cultivar/services/{recommendations,stats,rpg}.py`, `cultivar/routes/{curriculum,study,files}.py`, and `static/js/core/{dom,api}.js`. `server.py` shrunk from 7,988L → ~3,985L; test coverage rose from 29% → 48%.
- Enforced `fail_under = 43`, Ruff `C901`/`F401` on modular code, and ≤ 50-line function limits via `tests/test_code_quality.py`.
