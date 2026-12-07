"""File Explorer Blueprint: subject/skill folder tree, text editor, upload/download, and metadata."""
import os
import shutil
import time
from pathlib import Path

from flask import Blueprint, abort, jsonify, request, send_file

from cultivar.storage import read_filemeta, safe_subpath, write_filemeta

bp = Blueprint("files", __name__)
_DEPS = {}
_META_FIELDS = (
    "notes", "video_notes", "pdf_notes", "pdf_last_page",
    "pdf_last_offset", "pdf_zoom", "audio_last_position", "epub_last_location",
)


def init_deps(deps):
    """Inject server persistence and file-sanitization helpers."""
    _DEPS.clear()
    _DEPS.update(deps)


def _need(key):
    return _DEPS[key]


def _file_kind(filename):
    ext = Path(filename).suffix.lower()
    if ext in _need("AUDIO_EXTENSIONS"):
        return "audio"
    if ext in _need("VIDEO_EXTENSIONS"):
        return "video"
    if ext in _need("PDF_EXTENSIONS"):
        return "pdf"
    if ext in _need("EPUB_EXTENSIONS"):
        return "epub"
    if ext in _need("IMAGE_EXTENSIONS"):
        return "image"
    if ext in (".md", ".markdown"):
        return "markdown"
    if ext in _need("TEXT_EXTENSIONS"):
        return "text"
    return "file"


def _resolve_root(name, ref_type, ref_id):
    _need("ensure_profile")(name)
    return _need("_item_root_dir")(name, ref_type, ref_id)


def _resolve_target(name, ref_type, ref_id, rel_path):
    root = _resolve_root(name, ref_type, ref_id)
    if root is None:
        return None, None, (jsonify({"error": "Subject/skill not found"}), 404)
    target = safe_subpath(root, rel_path)
    return root, target, None


def _move_filemeta_entry(old_parent, old_name, new_parent, new_name):
    old_meta = read_filemeta(old_parent)
    if old_name not in old_meta:
        return
    entry = old_meta.pop(old_name)
    write_filemeta(old_parent, old_meta)
    new_meta = old_meta if new_parent == old_parent else read_filemeta(new_parent)
    new_meta[new_name] = entry
    write_filemeta(new_parent, new_meta)


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>")
def filetree_list(name, ref_type, ref_id):
    rel = request.args.get("path", "")
    _, target, err = _resolve_target(name, ref_type, ref_id, rel)
    if err:
        return err
    if target is None or not target.exists() or not target.is_dir():
        return jsonify({"error": "Folder not found"}), 404
    meta_name = _need("FILEMETA_NAME")
    meta = read_filemeta(target)
    folders, files = [], []
    for entry in sorted(target.iterdir(), key=lambda p: p.name.lower()):
        if entry.name == meta_name or entry.name.startswith("."):
            continue
        if entry.is_dir():
            cnt = sum(1 for p in entry.rglob("*") if p.is_file() and p.name != meta_name)
            folders.append({"name": entry.name, "file_count": cnt})
        else:
            fm = meta.get(entry.name, {})
            st = entry.stat()
            files.append({
                "name": entry.name,
                "size": st.st_size,
                "modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
                "kind": _file_kind(entry.name),
                "has_notes": bool(fm.get("notes") or fm.get("video_notes") or fm.get("pdf_notes")),
            })
    return jsonify({"path": rel, "folders": folders, "files": files})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/mkdir", methods=["POST"])
def filetree_mkdir(name, ref_type, ref_id):
    data = request.get_json(force=True)
    _, parent, err = _resolve_target(name, ref_type, ref_id, data.get("path", ""))
    if err:
        return err
    if parent is None or not parent.is_dir():
        return jsonify({"error": "Invalid location"}), 400
    unique = _need("_unique_dir")(parent, _need("_sanitize_folder_name")(data.get("name", "")))
    (parent / unique).mkdir(parents=True)
    return jsonify({"ok": True, "name": unique})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/newfile", methods=["POST"])
def filetree_newfile(name, ref_type, ref_id):
    data = request.get_json(force=True)
    _, parent, err = _resolve_target(name, ref_type, ref_id, data.get("path", ""))
    if err:
        return err
    if parent is None or not parent.is_dir():
        return jsonify({"error": "Invalid location"}), 400
    raw_name = (data.get("name") or "").strip()
    if not raw_name:
        return jsonify({"error": "Enter a filename"}), 400
    safe_name = _need("_sanitize_file_name")(raw_name)
    if Path(safe_name).suffix.lower() not in _need("TEXT_EXTENSIONS"):
        return jsonify({"error": "Only text/markdown/code file types can be created here - upload anything else instead."}), 400
    dest = parent / safe_name
    if dest.exists():
        return jsonify({"error": "A file with that name already exists here"}), 409
    dest.write_text(data.get("content", ""), encoding="utf-8")
    return jsonify({"ok": True, "filename": dest.name, "kind": _file_kind(dest.name)})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/read_text")
def filetree_read_text(name, ref_type, ref_id):
    _, target, err = _resolve_target(name, ref_type, ref_id, request.args.get("path", ""))
    if err:
        return err
    if target is None or not target.is_file():
        return jsonify({"error": "File not found"}), 404
    if target.stat().st_size > _need("WRITABLE_TEXT_MAX_BYTES"):
        return jsonify({"error": "File is too large to open in the in-app editor (2MB limit)."}), 400
    try:
        return jsonify({"content": target.read_text(encoding="utf-8")})
    except UnicodeDecodeError:
        return jsonify({"error": "This file isn't plain text (or uses an unsupported encoding) - it can't be opened in the editor."}), 400


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/write_text", methods=["PUT"])
def filetree_write_text(name, ref_type, ref_id):
    data = request.get_json(force=True)
    _, target, err = _resolve_target(name, ref_type, ref_id, data.get("path", ""))
    if err:
        return err
    if target is None or not target.is_file():
        return jsonify({"error": "File not found"}), 404
    if target.suffix.lower() not in _need("TEXT_EXTENSIONS"):
        return jsonify({"error": "This file type can't be edited as text"}), 400
    content = data.get("content", "")
    if len(content.encode("utf-8")) > _need("WRITABLE_TEXT_MAX_BYTES"):
        return jsonify({"error": "Content is too large to save (2MB limit)."}), 400
    target.write_text(content, encoding="utf-8")
    return jsonify({"ok": True, "size": target.stat().st_size})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/rename", methods=["POST"])
def filetree_rename(name, ref_type, ref_id):
    data = request.get_json(force=True)
    root, target, err = _resolve_target(name, ref_type, ref_id, data.get("path", ""))
    if err:
        return err
    if target is None or not target.exists() or target == root:
        return jsonify({"error": "Not found"}), 404
    is_dir = target.is_dir()
    sanitizer = _need("_sanitize_folder_name") if is_dir else _need("_sanitize_file_name")
    new_name = sanitizer(data.get("new_name", ""))
    if not new_name:
        return jsonify({"error": "Invalid name"}), 400
    if not is_dir and "." not in new_name and "." in target.name:
        new_name += target.suffix
    dest = target.parent / new_name
    if dest.exists() and dest != target:
        return jsonify({"error": "Something with that name already exists here"}), 409
    old_name = target.name
    target.rename(dest)
    if not is_dir:
        _move_filemeta_entry(dest.parent, old_name, dest.parent, new_name)
    return jsonify({"ok": True, "name": new_name})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/move", methods=["POST"])
def filetree_move(name, ref_type, ref_id):
    data = request.get_json(force=True)
    root, src, err = _resolve_target(name, ref_type, ref_id, data.get("path", ""))
    if err:
        return err
    dest_dir = safe_subpath(root, data.get("to_path", ""))
    if src is None or not src.exists() or src == root:
        return jsonify({"error": "Source not found"}), 404
    if dest_dir is None or not dest_dir.is_dir():
        return jsonify({"error": "Destination not found"}), 404
    if src.is_dir() and (dest_dir == src or str(dest_dir).startswith(str(src) + os.sep)):
        return jsonify({"error": "Can't move a folder into itself"}), 400
    dest = dest_dir / src.name
    if dest.exists():
        return jsonify({"error": "Something with that name already exists there"}), 409
    old_parent, old_name = src.parent, src.name
    shutil.move(str(src), str(dest))
    if not dest.is_dir():
        _move_filemeta_entry(old_parent, old_name, dest_dir, old_name)
    return jsonify({"ok": True})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/delete", methods=["POST"])
def filetree_delete(name, ref_type, ref_id):
    data = request.get_json(force=True)
    root, target, err = _resolve_target(name, ref_type, ref_id, data.get("path", ""))
    if err:
        return err
    if target is None or not target.exists() or target == root:
        return jsonify({"error": "Not found"}), 404
    if target.is_dir():
        shutil.rmtree(target)
    else:
        meta = read_filemeta(target.parent)
        meta.pop(target.name, None)
        write_filemeta(target.parent, meta)
        target.unlink()
    return jsonify({"ok": True})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/upload", methods=["POST"])
def filetree_upload(name, ref_type, ref_id):
    _need("ensure_profile")(name)
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400
    _, target_dir, err = _resolve_target(name, ref_type, ref_id, request.form.get("path", ""))
    if err:
        return err
    if target_dir is None or not target_dir.is_dir():
        return jsonify({"error": "Invalid destination folder"}), 400
    safe_name = _need("_sanitize_file_name")(file.filename)
    if not safe_name:
        return jsonify({"error": "Invalid filename"}), 400
    dest = target_dir / safe_name
    if dest.exists():
        stem, ext = os.path.splitext(safe_name)
        n = 2
        while (target_dir / f"{stem} ({n}){ext}").exists():
            n += 1
        dest = target_dir / f"{stem} ({n}){ext}"
    file.save(dest)
    return jsonify({"ok": True, "filename": dest.name, "size": dest.stat().st_size, "kind": _file_kind(dest.name)})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/download")
def filetree_download(name, ref_type, ref_id):
    root = _resolve_root(name, ref_type, ref_id)
    if root is None:
        abort(404)
    target = safe_subpath(root, request.args.get("path", ""))
    if target is None or not target.exists() or not target.is_file():
        abort(404)
    return send_file(target, as_attachment=(request.args.get("as_attachment") == "1"), download_name=target.name, conditional=True)


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/meta")
def filetree_get_meta(name, ref_type, ref_id):
    _, target, err = _resolve_target(name, ref_type, ref_id, request.args.get("path", ""))
    if err:
        return err
    if target is None or not target.is_file():
        return jsonify({"error": "File not found"}), 404
    return jsonify(read_filemeta(target.parent).get(target.name, {}))


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/meta", methods=["PUT"])
def filetree_put_meta(name, ref_type, ref_id):
    data = request.get_json(force=True)
    _, target, err = _resolve_target(name, ref_type, ref_id, data.get("path", ""))
    if err:
        return err
    if target is None or not target.is_file():
        return jsonify({"error": "File not found"}), 404
    meta = read_filemeta(target.parent)
    entry = meta.get(target.name, {})
    for field in _META_FIELDS:
        if field in data:
            entry[field] = data[field]
    entry["updated"] = _need("now_str")()
    meta[target.name] = entry
    write_filemeta(target.parent, meta)
    return jsonify({"ok": True, "meta": entry})


@bp.route("/api/<name>/filetree/<ref_type>/<ref_id>/siblings")
def filetree_siblings(name, ref_type, ref_id):
    root, target, err = _resolve_target(name, ref_type, ref_id, request.args.get("path", ""))
    if err:
        return err
    if target is None:
        return jsonify({"error": "Not found"}), 404
    folder = target.parent if target.is_file() else target
    kind_filter = request.args.get("kind", "audio")
    meta_name = _need("FILEMETA_NAME")
    items = [
        {"name": e.name, "path": str(folder.relative_to(root) / e.name) if folder != root else e.name}
        for e in sorted(folder.iterdir(), key=lambda p: p.name.lower())
        if e.is_file() and e.name != meta_name and _file_kind(e.name) == kind_filter
    ]
    return jsonify({"folder_path": str(folder.relative_to(root)) if folder != root else "", "items": items})


@bp.route("/api/<name>/files/<ref_type>/<ref_id>", methods=["POST"])
def upload_file(name, ref_type, ref_id):
    return filetree_upload(name, ref_type, ref_id)


@bp.route("/api/<name>/files/<ref_type>/<ref_id>")
def list_files(name, ref_type, ref_id):
    root = _resolve_root(name, ref_type, ref_id)
    if root is None:
        return jsonify([])
    meta_name = _need("FILEMETA_NAME")
    return jsonify([
        {"name": f.name, "size": f.stat().st_size, "modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(f.stat().st_mtime))}
        for f in sorted(root.iterdir()) if f.is_file() and f.name != meta_name
    ])


@bp.route("/api/<name>/files/<ref_type>/<ref_id>/<path:filename>")
def download_file(name, ref_type, ref_id, filename):
    root = _resolve_root(name, ref_type, ref_id)
    if root is None:
        abort(404)
    target = safe_subpath(root, filename)
    if target is None or not target.is_file():
        abort(404)
    return send_file(target, conditional=True)


@bp.route("/api/<name>/files/<ref_type>/<ref_id>/<path:filename>", methods=["DELETE"])
def delete_file(name, ref_type, ref_id, filename):
    root = _resolve_root(name, ref_type, ref_id)
    if root is None:
        return jsonify({"ok": True})
    target = safe_subpath(root, filename)
    if target and target.is_file():
        target.unlink()
    return jsonify({"ok": True})
