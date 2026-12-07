# AGENTS.md — Cultivar (`study-tracker`)

Offline-first local desktop study tracker + RPG/Botanarium/Industrial/Stock Market game (v3.0.0).

## Stack & Environment
- **Backend**: Python 3.10+ (verified on 3.15.2), Flask, `numpy`, `matplotlib`, `seaborn`, `Pillow`, `PyYAML`, `pywebview` (desktop).
- **Frontend**: Vanilla HTML/CSS/JS (no bundler, no framework). Core helpers in `static/js/core/`. Optional CDN libs (`marked`, `highlight.js`, `pdf.js`, `pdf-lib`, `jszip`, `epub.js`) load async in `index.html`.
- **Packaging / CI**: `requirements.txt` (headless), `requirements-desktop.txt`, `requirements-dev.txt`, `pyproject.toml` (enforces `fail_under = 43` coverage, Ruff `C901`/`F401` on `cultivar/` & `tests/`), `tests/`, `.github/workflows/ci.yml` + `codeql.yml`, `.github/dependabot.yml`. `.gitignore` ignores `saves/`, `cultivar.log`, and `__pycache__/`.
- **GitHub CLI**: `gh` is installed and authenticated as `hazalkoom`. Remotes: `origin` (`hazalkoom/study-tracker`) and `upstream` (`kiribunshin/study-tracker`). Default branch: `main`.

## Verified Commands
- `./scripts/agent/setup.sh` — Check/install required Python packages (`--user`, with `--break-system-packages` fallback) and verify `node`.
- `./scripts/agent/check.sh` — Auto-discover `*.py`/`*.js`/`*.sh`, run `ruff` (if installed), `tech_tree.yaml` load, and `pytest -m "not benchmark"`.
- `./scripts/agent/ci.sh` — List recent GitHub Actions runs on `origin` and print failed logs if the latest run failed.
- `./scripts/agent/status.sh` — Show current branch, remotes, ahead/behind vs `origin/main`, `git status -sb`, and last 5 commits.
- `./scripts/agent/branch.sh [--dry-run] <name>` — Create or switch to a feature branch from `main` (never pushes).
- `./scripts/agent/pr.sh [--dry-run]` — Refuse on `main`/detached HEAD; otherwise push current branch and open a PR via `gh pr create -R <owner/repo> --fill`.
- Manual syntax checks:
  - `python3 -m py_compile server.py desktop.py industrial_core.py industrial_routes.py`
  - `node --check app.js && node --check industrial.js && node --check stockmarket.js`

## UNVERIFIED Commands
- `./start.sh` — **UNVERIFIED** (Linux launcher; installs QtWebEngine if missing and backgrounds `desktop.py`).
- `start.bat` — **UNVERIFIED** (Windows launcher).
- `python3 desktop.py` — **UNVERIFIED** (requires GUI/display + QtWebEngine or WebKit2GTK).
- `python3 server.py` — **UNVERIFIED** (live HTTP server on `127.0.0.1:8080`).
- `./scripts/agent/pr.sh` live push/PR — **UNVERIFIED** (only `--dry-run` and `main`-branch refusal verified).

## Architecture Map
- `desktop.py` (348L): `pywebview` shell. Starts `server.app` on a daemon thread (`127.0.0.1`, prefers port `8080`); falls back to browser if `/api/boot_ok` does not confirm.
- `server.py` (~3,985L): Thin Flask app entrypoint + remaining routes (`profiles`, `botanarium`, `charts`, `themes`, `static`).
- `cultivar/`: Modular backend package (`catalogs/`, `storage.py`, `services/{recommendations,stats,rpg}.py`, `routes/{curriculum,study,files}.py`). Functions in `cultivar/storage.py`, `services/`, and `routes/` must stay ≤ 50 lines.
- `industrial_core.py` (2,886L): Pure-Python Industrial & Stock Market simulation (no Flask). Loads `tech_tree.yaml` (4,386L) via mtime-cached `load_tree()`.
- `industrial_routes.py` (929L): Flask Blueprint (`/api/<name>/industrial/*`, `/api/<name>/market/*`) using injected `_DEPS` and `@_locked`.
- Frontend: `index.html`, `static/js/core/{dom,api}.js`, `app.js`, `industrial.js`, `stockmarket.js`, `styles.css`, `industrial.css`, `sprites/`.
- Runtime data (untracked): `saves/<profile>/` (`config.json`, `data.json`, `.bak`, `_files/` with `.filemeta.json` sidecars), `cultivar.log`.
- Env vars: `CULTIVAR_PORT` (default `8080`), `CULTIVAR_FORCE_BROWSER=1`, `MPLCONFIGDIR` (set to writable dir like `/tmp/cultivar-mpl` in headless runs).

## Code Conventions
- Keep the flat root layout; do not introduce a frontend build step or framework.
- Keep `industrial_core.py` pure Python (no Flask imports) and `industrial_routes.py` decoupled via `init_deps()` (never import `server.py`).
- Wrap industrial/market state-mutating routes with `@_locked` to prevent concurrent `data.json` races.
- `APP_VERSION` in `server.py` is the single source of truth (exposed at `GET /api/version`).
- Emit UTF-8 JSON (`ensure_ascii=False`).
- Target reads with `grep -n` + line-bounded `read_file` on large files (`server.py`, `app.js`, `tech_tree.yaml`).

## Gotchas
- `GITHUB_REPO = "kiribunshin/study-tracker"` in `server.py` still points to upstream.
- Having both `origin` and `upstream` causes bare `gh` commands to fail with "No default remote repository"; pass `-R hazalkoom/study-tracker` or run `gh repo set-default`.
- Matplotlib warns when `~/.config/matplotlib` is read-only; set `MPLCONFIGDIR=/tmp/cultivar-mpl`.

## Never Do
- Never modify, commit, or delete user data in `saves/` or runtime logs/caches (`cultivar.log`, `__pycache__/`).
- Never import `server.py` in `industrial_routes.py` or Flask in `industrial_core.py`.
- Never bind Flask to any host other than `127.0.0.1`.
- Never force-push, and never commit or push directly to `main`.

## Git Workflow Rules
- Always work on a feature branch; never commit to the default branch (`main`).
- Ask the user before any push, merge, rebase, or destructive command (`reset --hard`, `clean`, force push, branch deletion).
- Make small, focused commits with clear messages.
