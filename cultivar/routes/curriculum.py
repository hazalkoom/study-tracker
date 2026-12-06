"""Curriculum CRUD Blueprint: academic years, exam periods, vacations, subjects, skills, categories."""
import shutil

from flask import Blueprint, jsonify, request

bp = Blueprint("curriculum", __name__)
_DEPS = {}


def init_deps(deps):
    """Inject server persistence and helper functions (avoids importing server.py)."""
    _DEPS.clear()
    _DEPS.update(deps)


def _need(key):
    return _DEPS[key]


def _add_year_subitem(name, year_id, field, item, resp_key):
    _need("ensure_profile")(name)
    cfg = _need("load_config")(name)
    for y in cfg.get("academic_years", []):
        if y["id"] == year_id:
            y.setdefault(field, []).append(item)
            _need("save_config")(name, cfg)
            return jsonify({"ok": True, resp_key: item})
    return jsonify({"error": "Year not found"}), 404


def _delete_year_subitem(name, year_id, field, item_id):
    _need("ensure_profile")(name)
    cfg = _need("load_config")(name)
    for y in cfg.get("academic_years", []):
        if y["id"] == year_id:
            y[field] = [x for x in y.get(field, []) if x["id"] != item_id]
            break
    _need("save_config")(name, cfg)
    return jsonify({"ok": True})


def _add_category(name, cfg_key):
    _need("ensure_profile")(name)
    cat_name = ((request.get_json(force=True) or {}).get("name") or "").strip()
    if not cat_name:
        return jsonify({"error": "Category name required"}), 400
    cfg = _need("load_config")(name)
    existing = next((c for c in cfg.get(cfg_key, []) if c["name"].lower() == cat_name.lower()), None)
    if existing:
        return jsonify({"ok": True, "category": existing})
    cat = {"id": _need("gen_id")(8), "name": cat_name}
    cfg.setdefault(cfg_key, []).append(cat)
    _need("save_config")(name, cfg)
    return jsonify({"ok": True, "category": cat})


def _delete_category(name, cfg_key, item_key, kind, cat_id):
    _need("ensure_profile")(name)
    cfg = _need("load_config")(name)
    cfg[cfg_key] = [c for c in cfg.get(cfg_key, []) if c["id"] != cat_id]
    reconcile = _need("_reconcile_item_folder")
    for item in cfg.get(item_key, []):
        if item.get("category_id") == cat_id and not item.get("archived"):
            item["category_id"] = ""
            reconcile(name, cfg, item, kind)
    _need("save_config")(name, cfg)
    return jsonify({"ok": True})


def _remove_item_folder(name, folder_rel):
    if not folder_rel:
        return
    base = _need("files_dir")(name)
    fd = base / folder_rel
    if not fd.exists():
        return
    shutil.rmtree(fd, ignore_errors=True)
    try:
        fd.parent.relative_to(base)
        if fd.parent != base and fd.parent.exists() and not any(fd.parent.iterdir()):
            fd.parent.rmdir()
    except Exception:
        pass


def _delete_curriculum_item(name, item_id, cfg_key, kind, id_field):
    _need("ensure_profile")(name)
    cfg = _need("load_config")(name)
    item = next((x for x in cfg.get(cfg_key, []) if x["id"] == item_id), None)
    if not item:
        return jsonify({"ok": True})
    folder_rel = None if item.get("archived") else _need("_reconcile_item_folder")(name, cfg, item, kind)
    d = _need("load_data")(name)
    has_history = any(r.get(id_field) == item_id for r in d.get("self_study", []))
    if kind == "subject":
        has_history = has_history or (
            any(r.get("subject_id") == item_id for r in d.get("attendance", []))
            or any(e.get("subject_id") == item_id and e.get("status") != "scheduled" for e in d.get("exams", []))
        )
        d["exams"] = [
            e for e in d.get("exams", [])
            if not (e.get("subject_id") == item_id and (e.get("status") == "scheduled" or not has_history))
        ]
    if has_history:
        item.update({"archived": True, "archived_at": _need("now_str")(), "schedule": [], "folder": None})
    else:
        cfg[cfg_key] = [x for x in cfg.get(cfg_key, []) if x["id"] != item_id]
    _need("save_data")(name, d)
    _need("save_config")(name, cfg)
    _remove_item_folder(name, folder_rel)
    return jsonify({"ok": True, "archived": has_history})


@bp.route("/api/<name>/years", methods=["POST"])
def add_year(name):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    year = {
        "id": _need("gen_id")(8),
        "label": data["label"],
        "start_date": data["start_date"],
        "end_date": data["end_date"],
        "exam_periods": [],
        "vacation_weeks": [],
    }
    cfg = _need("load_config")(name)
    cfg.setdefault("academic_years", []).append(year)
    _need("save_config")(name, cfg)
    return jsonify({"ok": True, "year": year})


@bp.route("/api/<name>/years/<year_id>", methods=["PUT"])
def update_year(name, year_id):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    cfg = _need("load_config")(name)
    for y in cfg.get("academic_years", []):
        if y["id"] == year_id:
            y.update(data)
            break
    _need("save_config")(name, cfg)
    return jsonify({"ok": True})


@bp.route("/api/<name>/years/<year_id>", methods=["DELETE"])
def delete_year(name, year_id):
    _need("ensure_profile")(name)
    cfg = _need("load_config")(name)
    cfg["academic_years"] = [y for y in cfg.get("academic_years", []) if y["id"] != year_id]
    _need("save_config")(name, cfg)
    return jsonify({"ok": True})


@bp.route("/api/<name>/years/<year_id>/exam_periods", methods=["POST"])
def add_exam_period(name, year_id):
    data = request.get_json(force=True)
    period = {"id": _need("gen_id")(8), "label": data.get("label", "Exam Period"), "start_date": data["start_date"], "end_date": data["end_date"]}
    return _add_year_subitem(name, year_id, "exam_periods", period, "period")


@bp.route("/api/<name>/years/<year_id>/exam_periods/<period_id>", methods=["DELETE"])
def delete_exam_period(name, year_id, period_id):
    return _delete_year_subitem(name, year_id, "exam_periods", period_id)


@bp.route("/api/<name>/years/<year_id>/vacation_weeks", methods=["POST"])
def add_vacation_week(name, year_id):
    data = request.get_json(force=True)
    vac = {"id": _need("gen_id")(8), "label": data.get("label", "Vacation"), "start_date": data["start_date"], "end_date": data["end_date"]}
    return _add_year_subitem(name, year_id, "vacation_weeks", vac, "vacation")


@bp.route("/api/<name>/years/<year_id>/vacation_weeks/<vac_id>", methods=["DELETE"])
def delete_vacation_week(name, year_id, vac_id):
    return _delete_year_subitem(name, year_id, "vacation_weeks", vac_id)


@bp.route("/api/<name>/subjects", methods=["POST"])
def add_subject(name):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    subject = {
        "id": _need("gen_id")(8), "name": data["name"], "color": data.get("color", "#4a90d9"),
        "difficulty": data.get("difficulty", 5), "year_id": data.get("year_id", ""),
        "category_id": data.get("category_id", ""), "schedule": data.get("schedule", []), "folder": None,
    }
    cfg = _need("load_config")(name)
    cfg.setdefault("subjects", []).append(subject)
    _need("_reconcile_item_folder")(name, cfg, subject, "subject")
    _need("save_config")(name, cfg)
    return jsonify({"ok": True, "subject": subject})


@bp.route("/api/<name>/subjects/<sub_id>", methods=["PUT"])
def update_subject(name, sub_id):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    cfg = _need("load_config")(name)
    for s in cfg.get("subjects", []):
        if s["id"] == sub_id:
            s.update(data)
            _need("_reconcile_item_folder")(name, cfg, s, "subject")
            break
    _need("save_config")(name, cfg)
    return jsonify({"ok": True})


@bp.route("/api/<name>/subjects/<sub_id>", methods=["DELETE"])
def delete_subject(name, sub_id):
    return _delete_curriculum_item(name, sub_id, "subjects", "subject", "subject_id")


@bp.route("/api/<name>/skill_categories", methods=["POST"])
def add_skill_category(name):
    return _add_category(name, "skill_categories")


@bp.route("/api/<name>/skill_categories/<cat_id>", methods=["DELETE"])
def delete_skill_category(name, cat_id):
    return _delete_category(name, "skill_categories", "skills", "skill", cat_id)


@bp.route("/api/<name>/subject_categories", methods=["POST"])
def add_subject_category(name):
    return _add_category(name, "subject_categories")


@bp.route("/api/<name>/subject_categories/<cat_id>", methods=["DELETE"])
def delete_subject_category(name, cat_id):
    return _delete_category(name, "subject_categories", "subjects", "subject", cat_id)


@bp.route("/api/<name>/skills", methods=["POST"])
def add_skill(name):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    skill = {
        "id": _need("gen_id")(8), "name": data["name"], "category_id": data.get("category_id", ""),
        "difficulty": data.get("difficulty", 5), "color": data.get("color", "#e91e63"),
        "schedule": data.get("schedule", []), "folder": None,
    }
    cfg = _need("load_config")(name)
    cfg.setdefault("skills", []).append(skill)
    _need("_reconcile_item_folder")(name, cfg, skill, "skill")
    _need("save_config")(name, cfg)
    return jsonify({"ok": True, "skill": skill})


@bp.route("/api/<name>/skills/<skill_id>", methods=["PUT"])
def update_skill(name, skill_id):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    cfg = _need("load_config")(name)
    for s in cfg.get("skills", []):
        if s["id"] == skill_id:
            s.update(data)
            _need("_reconcile_item_folder")(name, cfg, s, "skill")
            break
    _need("save_config")(name, cfg)
    return jsonify({"ok": True})


@bp.route("/api/<name>/skills/<skill_id>", methods=["DELETE"])
def delete_skill(name, skill_id):
    return _delete_curriculum_item(name, skill_id, "skills", "skill", "skill_id")
