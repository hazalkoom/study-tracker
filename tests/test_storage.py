"""Unit tests for cultivar.storage (profile path validation, atomic JSON cache, locks, backups)."""
import pytest

from cultivar import storage


def test_safe_profile_dir_allows_valid_and_rejects_traversal(tmp_path):
    assert storage.safe_profile_dir(tmp_path, "default") == (tmp_path / "default").resolve()
    assert storage.safe_profile_dir(tmp_path, "ci_test-1") == (tmp_path / "ci_test-1").resolve()

    for bad in ("../escape", "a/b", "", ".", "..", "bad name"):
        with pytest.raises(ValueError, match="Invalid profile"):
            storage.safe_profile_dir(tmp_path, bad)


def test_atomic_write_and_cached_read_returns_fresh_copy(tmp_path):
    storage.clear_json_cache()
    target = tmp_path / "data.json"
    storage.atomic_write_json(target, {"xp": 10, "items": [1, 2]})

    first = storage.load_json_file(target)
    first["xp"] = 999
    first["items"].append(3)

    second = storage.load_json_file(target)
    assert second == {"xp": 10, "items": [1, 2]}


def test_cache_invalidates_on_external_file_change(tmp_path):
    storage.clear_json_cache()
    target = tmp_path / "config.json"
    target.write_text('{"v": 1}', encoding="utf-8")
    assert storage.load_json_file(target) == {"v": 1}

    target.write_text('{"v": 2, "extra": true}', encoding="utf-8")
    assert storage.load_json_file(target) == {"v": 2, "extra": True}


def test_backup_file_creates_bak(tmp_path):
    target = tmp_path / "data.json"
    target.write_text('{"old": true}', encoding="utf-8")
    storage.backup_file(target)
    bak = tmp_path / "data.json.bak"
    assert bak.exists()
    assert bak.read_text(encoding="utf-8") == '{"old": true}'


def test_lock_for_returns_same_reentrant_lock_per_profile():
    lock_a1 = storage.lock_for("alpha")
    lock_a2 = storage.lock_for("alpha")
    lock_b = storage.lock_for("beta")
    assert lock_a1 is lock_a2
    assert lock_a1 is not lock_b
    with lock_a1:
        with lock_a1:
            assert True


def test_filemeta_roundtrip_and_cleanup(tmp_path):
    storage.write_filemeta(tmp_path, {"notes.md": {"notes": "hello"}})
    assert storage.read_filemeta(tmp_path) == {"notes.md": {"notes": "hello"}}

    storage.write_filemeta(tmp_path, {})
    assert not (tmp_path / ".filemeta.json").exists()
    assert storage.read_filemeta(tmp_path) == {}
