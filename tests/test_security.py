"""Security regression tests for updater, path traversal, and profile input validation."""
import io
import zipfile

import pytest

import server


def test_validate_https_url_accepts_https():
    url = "https://api.github.com/repos/hazalkoom/study-tracker"
    assert server._validate_https_url(url) == url


@pytest.mark.parametrize(
    "bad_url",
    [
        "file:///etc/passwd",
        "http://example.com/update.zip",
        "ftp://example.com/a",
        "",
        "javascript:alert(1)",
    ],
)
def test_validate_https_url_rejects_unsafe_schemes(bad_url):
    with pytest.raises(ValueError, match="Refusing non-HTTPS URL"):
        server._validate_https_url(bad_url)


def _make_zip_bytes(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries:
            zf.writestr(name, data)
    buf.seek(0)
    return buf


def test_safe_extract_zip_allows_normal_archive(tmp_path):
    buf = _make_zip_bytes([("repo-main/hello.txt", "world")])
    with zipfile.ZipFile(buf) as zf:
        server._safe_extract_zip(zf, tmp_path)
    assert (tmp_path / "repo-main" / "hello.txt").read_text(encoding="utf-8") == "world"


@pytest.mark.parametrize(
    "bad_member",
    [
        "../evil.txt",
        "sub/../../escape.txt",
        "/tmp/abs.txt",
    ],
)
def test_safe_extract_zip_blocks_zip_slip(tmp_path, bad_member):
    dest = tmp_path / "extract"
    dest.mkdir()
    buf = _make_zip_bytes([(bad_member, "pwned")])
    with zipfile.ZipFile(buf) as zf:
        with pytest.raises(ValueError, match="Unsafe zip member path"):
            server._safe_extract_zip(zf, dest)
    assert not (tmp_path / "evil.txt").exists()
    assert not (tmp_path / "escape.txt").exists()


def test_safe_extract_zip_blocks_symlinks(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        info = zipfile.ZipInfo("repo-main/link")
        info.create_system = 3
        info.external_attr = 0o120777 << 16
        zf.writestr(info, "/etc/passwd")
    buf.seek(0)
    with zipfile.ZipFile(buf) as zf:
        with pytest.raises(ValueError, match="Refusing symlink in archive"):
            server._safe_extract_zip(zf, tmp_path)


def test_sprites_route_blocks_path_traversal(isolated_client):
    for path in ("/sprites/../../server.py", "/sprites/%2e%2e/server.py"):
        res = isolated_client.get(path)
        assert res.status_code == 404


def test_safe_subpath_blocks_traversal(tmp_path):
    assert server._safe_subpath(tmp_path, "../secret.txt") is None
    assert server._safe_subpath(tmp_path, "a/../../secret.txt") is None
    # Leading '/' is stripped so paths remain anchored inside root
    assert server._safe_subpath(tmp_path, "/etc/passwd") == (tmp_path / "etc" / "passwd").resolve()

    ok = server._safe_subpath(tmp_path, "notes/hello.txt")
    assert ok == (tmp_path / "notes" / "hello.txt").resolve()


@pytest.mark.parametrize("bad_name", ["../escape", "a/b", ""])
def test_create_profile_rejects_traversal_names(isolated_client, bad_name):
    res = isolated_client.post("/api/profiles", json={"name": bad_name})
    assert res.status_code == 400
