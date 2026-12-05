"""Performance benchmark tests for Cultivar hot paths."""
import os
import statistics
import time

import pytest

import industrial_core as ic

_BENCH_ROWS = []


@pytest.fixture(scope="session", autouse=True)
def _emit_benchmark_summary():
    """Print and optionally append a Markdown benchmark summary to GITHUB_STEP_SUMMARY."""
    yield
    if not _BENCH_ROWS:
        return
    lines = [
        "### Cultivar Benchmark Results",
        "",
        "| Benchmark | Iterations | Min (ms) | Median (ms) | Max (ms) |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, iters, mn, med, mx in _BENCH_ROWS:
        lines.append(f"| `{name}` | {iters} | {mn:.2f} | {med:.2f} | {mx:.2f} |")
    table = "\n".join(lines) + "\n"
    print("\n" + table)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(table)


def _time_fn(name, fn, iterations=5):
    samples_ms = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        fn()
        samples_ms.append((time.perf_counter() - t0) * 1000.0)
    _BENCH_ROWS.append(
        (name, iterations, min(samples_ms), statistics.median(samples_ms), max(samples_ms))
    )


@pytest.mark.benchmark
def test_bench_load_tree():
    _time_fn("industrial_core.load_tree()", ic.load_tree, iterations=5)


@pytest.mark.benchmark
def test_bench_industrial_tick():
    d = {}
    ind = ic.ensure_state(d)

    def _tick():
        ind["last_tick"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 3600))
        ic.run_tick(d, ind)

    _time_fn("industrial_core.run_tick(3600s)", _tick, iterations=10)


@pytest.mark.benchmark
def test_bench_api_data_bundle(seeded_profile):
    client, name = seeded_profile

    def _get():
        r = client.get(f"/api/{name}/data")
        assert r.status_code == 200

    _time_fn("GET /api/<profile>/data", _get, iterations=10)


@pytest.mark.benchmark
def test_bench_api_industrial_state(seeded_profile):
    client, name = seeded_profile

    def _get():
        r = client.get(f"/api/{name}/industrial/state")
        assert r.status_code == 200

    _time_fn("GET /api/<profile>/industrial/state", _get, iterations=10)


@pytest.mark.benchmark
def test_bench_api_market_overview(seeded_profile):
    client, name = seeded_profile

    def _get():
        r = client.get(f"/api/{name}/market/overview")
        assert r.status_code == 200

    _time_fn("GET /api/<profile>/market/overview", _get, iterations=10)
