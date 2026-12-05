"""Contract tests for industrial and stock market HTTP routes."""


def test_industrial_state_tree_wiki_and_warehouse_rename(seeded_profile):
    client, name = seeded_profile

    state_res = client.get(f"/api/{name}/industrial/state")
    assert state_res.status_code == 200
    state = state_res.get_json()
    assert "warehouses" in state and len(state["warehouses"]) >= 1

    wid = state["warehouses"][0]["id"]
    ren_res = client.post(
        f"/api/{name}/industrial/warehouse/rename",
        json={"warehouse_id": wid, "name": "Main Silo"},
    )
    assert ren_res.status_code == 200
    assert ren_res.get_json()["name"] == "Main Silo"

    tree_res = client.get(f"/api/{name}/industrial/tree")
    assert tree_res.status_code == 200
    assert "nodes" in tree_res.get_json()

    wiki_res = client.get(f"/api/{name}/industrial/wiki")
    assert wiki_res.status_code == 200
    assert isinstance(wiki_res.get_json(), dict)


def test_market_overview_item_news_info_and_validation(seeded_profile):
    client, name = seeded_profile

    ov_res = client.get(f"/api/{name}/market/overview")
    assert ov_res.status_code == 200
    ov = ov_res.get_json()
    assert "rows" in ov and len(ov["rows"]) > 0

    first_item = ov["rows"][0]["item"]
    item_res = client.get(f"/api/{name}/market/item/{first_item}")
    assert item_res.status_code == 200

    assert client.get(f"/api/{name}/market/news").status_code == 200
    assert client.get(f"/api/{name}/market/info").status_code == 200

    bad_place = client.post(f"/api/{name}/industrial/place", json={})
    assert bad_place.status_code == 400

    bad_trade = client.post(
        f"/api/{name}/market/trade",
        json={"side": "buy", "item": "nonexistent_item_xyz", "qty": 1},
    )
    assert bad_trade.status_code in (400, 404)
