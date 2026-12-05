"""Pytest fixtures providing isolated temporary saves for Cultivar tests."""
import os

import pytest

os.environ.setdefault("MPLCONFIGDIR", "/tmp/cultivar-mpl")

import server


@pytest.fixture()
def isolated_client(tmp_path, monkeypatch):
    """Yield a Flask test_client backed by an isolated temporary saves directory."""
    tmp_saves = tmp_path / "saves"
    tmp_saves.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(server, "SAVES_DIR", tmp_saves)
    monkeypatch.setattr(server, "UPDATE_STATE_PATH", tmp_saves / "_update_state.json")
    return server.app.test_client()


@pytest.fixture()
def seeded_profile(isolated_client):
    """Create a clean test profile and yield (client, profile_name)."""
    name = "ci_test"
    res = isolated_client.post("/api/profiles", json={"name": name})
    assert res.status_code == 200, res.get_data(as_text=True)
    return isolated_client, name
