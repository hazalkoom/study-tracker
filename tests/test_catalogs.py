"""Tests for extracted cultivar.catalogs package and backwards-compatible server exports."""
import cultivar.catalogs as catalogs
import server


def test_catalogs_export_expected_symbols():
    assert len(catalogs.PLANT_DEFS) >= 30
    assert len(catalogs.BOOK_ENTRIES) >= 30
    assert len(catalogs.BADGE_DEFS) > 0
    assert len(catalogs.QUEST_DEFS) > 0
    assert catalogs.ECON_COST_MULT > 0
    assert callable(catalogs.plant_max_level)
    assert callable(catalogs.compute_theme_session_multipliers)


def test_server_reexports_catalogs_identically():
    assert server.PLANT_DEFS is catalogs.PLANT_DEFS
    assert server.BOOK_ENTRIES is catalogs.BOOK_ENTRIES
    assert server.BADGE_DEFS is catalogs.BADGE_DEFS
    assert server.QUEST_DEFS is catalogs.QUEST_DEFS
    assert server.ECON_COST_MULT == catalogs.ECON_COST_MULT
