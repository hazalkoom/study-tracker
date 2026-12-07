"""Contract-level HTTP smoke tests for Cultivar."""
import server


def test_index_page(isolated_client):
    res = isolated_client.get("/")
    assert res.status_code == 200
    assert b"Cultivar" in res.data
    assert isolated_client.get("/static/js/core/dom.js").status_code == 200
    assert isolated_client.get("/static/js/core/api.js").status_code == 200


def test_api_version(isolated_client):
    res = isolated_client.get("/api/version")
    assert res.status_code == 200
    payload = res.get_json()
    assert isinstance(payload, dict)
    assert payload["version"] == server.APP_VERSION


def test_profile_lifecycle_and_core_routes(seeded_profile):
    client, name = seeded_profile

    profiles_res = client.get("/api/profiles")
    assert profiles_res.status_code == 200
    names = [p["name"] for p in profiles_res.get_json()]
    assert name in names

    for path in (
        f"/api/{name}/config",
        f"/api/{name}/data",
        f"/api/{name}/industrial/state",
        f"/api/{name}/market/overview",
    ):
        r = client.get(path)
        assert r.status_code == 200, f"{path} returned {r.status_code}: {r.get_data(as_text=True)}"
        assert isinstance(r.get_json(), dict), f"{path} did not return JSON object"
