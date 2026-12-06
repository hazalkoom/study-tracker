"""Reusable storage, per-profile locking, atomic JSON I/O, and path/zip helpers."""
import json
import os
import re
import shutil
import threading
import time
import urllib.parse
from collections import defaultdict
from pathlib import Path

_PROFILE_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_UTF8_SEQ = re.compile(
    rb"[\xc2-\xdf][\x80-\xbf]|\xe0[\xa0-\xbf][\x80-\xbf]|[\xe1-\xec\xee\xef][\x80-\xbf]{2}"
    rb"|\xed[\x80-\x9f][\x80-\xbf]|\xf0[\x90-\xbf][\x80-\xbf]{2}|[\xf1-\xf3][\x80-\xbf]{3}"
    rb"|\xf4[\x80-\x8f][\x80-\xbf]{2}|[\x80-\xff]"
)

_JSON_TEXT_CACHE = {}
_JSON_CACHE_LOCK = threading.Lock()
_PROFILE_LOCKS = defaultdict(threading.RLock)
_PROFILE_LOCKS_GUARD = threading.Lock()


def validate_https_url(url):
    """Ensure updater requests only use HTTPS URLs with a valid host."""
    parsed = urllib.parse.urlparse(str(url or ""))
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"Refusing non-HTTPS URL: {url}")
    return url


def safe_extract_zip(zf, dest_dir):
    """Extract a ZipFile into dest_dir while blocking Zip Slip and symlinks."""
    dest_root = Path(dest_dir).resolve()
    for info in zf.infolist():
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            raise ValueError(f"Refusing symlink in archive: {info.filename}")
        target = (dest_root / info.filename).resolve()
        try:
            target.relative_to(dest_root)
        except ValueError:
            raise ValueError(f"Unsafe zip member path: {info.filename}")
    zf.extractall(dest_root)


def safe_profile_dir(saves_dir, profile):
    """Resolve and validate a profile directory inside saves_dir."""
    name = str(profile or "")
    if not _PROFILE_NAME_RE.fullmatch(name):
        raise ValueError(f"Invalid profile name: {profile}")
    base = os.path.realpath(str(saves_dir))
    fullpath = os.path.realpath(os.path.normpath(os.path.join(base, name)))
    if not fullpath.startswith(base + os.sep):
        raise ValueError(f"Invalid profile path: {profile}")
    return Path(fullpath)


def safe_subpath(root, rel_path):
    """Resolve rel_path inside root, returning None if it escapes root."""
    rel = (rel_path or "").strip().strip("/")
    base = os.path.realpath(str(root))
    if not rel:
        return Path(base)
    fullpath = os.path.realpath(os.path.normpath(os.path.join(base, rel)))
    if not fullpath.startswith(base + os.sep):
        return None
    return Path(fullpath)


def decode_legacy_bytes(raw):
    """Decode UTF-8-SIG or mixed UTF-8 / cp1252 legacy save bytes."""
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass

    def _one(m):
        b = m.group(0)
        if len(b) > 1:
            return b.decode("utf-8")
        try:
            return b.decode("cp1252")
        except UnicodeDecodeError:
            return b.decode("latin-1")

    out, pos = [], 0
    for m in _UTF8_SEQ.finditer(raw):
        out.append(raw[pos:m.start()].decode("ascii", "replace"))
        out.append(_one(m))
        pos = m.end()
    out.append(raw[pos:].decode("ascii", "replace"))
    return "".join(out)


def clear_json_cache():
    """Clear the in-memory JSON text cache (useful in tests)."""
    with _JSON_CACHE_LOCK:
        _JSON_TEXT_CACHE.clear()


def load_json_file(path):
    """Load JSON using an mtime+size text cache; always returns a fresh object."""
    p = Path(path)
    st = p.stat()
    key = str(p.resolve())
    sig = (st.st_mtime_ns, st.st_size)
    with _JSON_CACHE_LOCK:
        cached = _JSON_TEXT_CACHE.get(key)
        if cached and cached[0] == sig:
            return json.loads(cached[1])
    text = decode_legacy_bytes(p.read_bytes())
    obj = json.loads(text)
    with _JSON_CACHE_LOCK:
        _JSON_TEXT_CACHE[key] = (sig, text)
    return obj


def backup_file(path):
    """Copy path to <path>.bak if it exists; non-fatal on OS errors."""
    p = Path(path)
    if p.exists():
        try:
            shutil.copy(p, p.parent / (p.name + ".bak"))
        except Exception:
            pass


def lock_for(profile):
    """Return the reentrant lock associated with a profile name."""
    with _PROFILE_LOCKS_GUARD:
        return _PROFILE_LOCKS[profile]


def atomic_write_json(path, data):
    """Atomically write JSON with fsync, Windows replace-retry, and cache update."""
    p = Path(path)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    tmp_path = p.parent / f"{p.name}.tmp{os.getpid()}_{threading.get_ident()}"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    for attempt in range(8):
        try:
            os.replace(tmp_path, p)
            break
        except PermissionError:
            if attempt == 7:
                raise
            time.sleep(0.05 * (attempt + 1))
    st = p.stat()
    with _JSON_CACHE_LOCK:
        _JSON_TEXT_CACHE[str(p.resolve())] = ((st.st_mtime_ns, st.st_size), text)


def read_filemeta(folder_abs, filename=".filemeta.json"):
    """Read per-folder file metadata sidecar, returning {} if missing or invalid."""
    p = Path(folder_abs) / filename
    if not p.exists():
        return {}
    try:
        return load_json_file(p)
    except Exception:
        return {}


def write_filemeta(folder_abs, meta, filename=".filemeta.json"):
    """Write per-folder file metadata sidecar, removing it when empty."""
    p = Path(folder_abs) / filename
    if not meta:
        if p.exists():
            try:
                p.unlink()
            except Exception:
                pass
        return
    atomic_write_json(p, meta)
