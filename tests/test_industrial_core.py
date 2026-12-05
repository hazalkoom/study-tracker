"""Pure-Python unit tests for industrial_core.py."""
import time

import industrial_core as ic


def test_load_tree_structure():
    tree = ic.load_tree()
    assert isinstance(tree, dict)
    assert "meta" in tree
    assert "nodes" in tree
    assert len(tree["nodes"]) > 200


def test_ensure_state_defaults():
    d = {}
    ind = ic.ensure_state(d)
    assert isinstance(ind, dict)
    assert "warehouses" in ind and len(ind["warehouses"]) >= 1
    assert "cards" in ind and isinstance(ind["cards"], list)
    assert "researched" in ind and isinstance(ind["researched"], list)
    assert "power" in ind and isinstance(ind["power"], dict)


def test_run_tick_and_catchup_cap():
    d = {}
    ind = ic.ensure_state(d)

    ind["last_tick"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 60))
    dt = ic.run_tick(d, ind)
    assert 55.0 <= dt <= 65.0

    # Elapsed time beyond MAX_TICK_CATCHUP_SECONDS (14 days) must be clamped
    ind["last_tick"] = time.strftime(
        "%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - (30 * 24 * 3600))
    )
    dt_clamped = ic.run_tick(d, ind)
    assert dt_clamped == ic.MAX_TICK_CATCHUP_SECONDS
