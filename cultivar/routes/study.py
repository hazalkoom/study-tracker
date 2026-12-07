"""Study Blueprint: focus (self_study), attendance + autofill, exams, and events."""
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request

from cultivar.catalogs.balance import DEFAULT_ATTENDANCE_MINUTES_FALLBACK

bp = Blueprint("study", __name__)
_DEPS = {}
_DAY_NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def init_deps(deps):
    """Inject server persistence and RPG/Botanarium helper functions."""
    _DEPS.clear()
    _DEPS.update(deps)


def _need(key):
    return _DEPS[key]


def _compute_focus_created(record_date, time_str, minutes):
    if time_str:
        try:
            hh, mm = time_str.split(":")
            start_dt = datetime.strptime(record_date, "%Y-%m-%d") + timedelta(hours=int(hh), minutes=int(mm))
            return (start_dt + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S")
        except Exception:
            pass
    return _need("now_str")()


def _clamp_exam_score(score):
    return max(0, min(20, float(score))) if score is not None else None


def _daterange(start_str, end_str):
    cur = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")
    one_day = timedelta(days=1)
    while cur <= end:
        yield cur.strftime("%Y-%m-%d")
        cur += one_day


def _date_in_range(date_str, start, end):
    return bool(start and end and start <= date_str <= end)


def _slot_applies_on_date(sch, date_str):
    ef, et = sch.get("effective_from"), sch.get("effective_to")
    if (ef and date_str < ef) or (et and date_str > et):
        return False
    rec = sch.get("recurrence") or "weekly"
    anchor = sch.get("anchor_date")
    if rec == "weekly" or not anchor:
        return True
    interval = {"biweekly": 2, "triweekly": 3, "monthly": 4}.get(rec, 1)
    try:
        def _monday(s):
            dt = datetime.strptime(s, "%Y-%m-%d")
            return dt - timedelta(days=dt.weekday())
        weeks = (_monday(date_str) - _monday(anchor)).days // 7
    except Exception:
        return True
    return weeks >= 0 and weeks % interval == 0


def _global_holiday_on(cfg, date_str):
    md = date_str[5:]
    for h in cfg.get("global_holidays", []):
        s, e = h.get("start_date") or "", (h.get("end_date") or h.get("start_date") or "")
        if not s:
            continue
        if h.get("yearly"):
            sm, em = s[5:], e[5:]
            if (sm <= md <= em) if sm <= em else (md >= sm or md <= em):
                return True
        elif s <= date_str <= e:
            return True
    return False


def _slot_minutes(sch):
    try:
        sh, sm = (sch.get("start") or "08:00").split(":")
        eh, em = (sch.get("end") or sch.get("start") or "09:00").split(":")
        return max(15, (int(eh) * 60 + int(em)) - (int(sh) * 60 + int(sm)))
    except Exception:
        return DEFAULT_ATTENDANCE_MINUTES_FALLBACK


def _slot_ended_for_today(sch, date_str, today, now_dt):
    if date_str != today:
        return True
    try:
        eh0, em0 = (sch.get("end") or sch.get("start") or "09:00").split(":")
        return int(eh0) * 60 + int(em0) <= now_dt.hour * 60 + now_dt.minute
    except Exception:
        return False


def _autofill_subject(cfg, yr, s, d, existing, legacy_existing, default_status, today, now_dt):
    range_start, range_end = yr["start_date"], min(today, yr["end_date"])
    if range_start > range_end:
        return 0
    created = 0
    for date_str in _daterange(range_start, range_end):
        if any(_date_in_range(date_str, p.get("start_date"), p.get("end_date")) for p in yr.get("exam_periods", [])):
            continue
        if any(_date_in_range(date_str, v.get("start_date"), v.get("end_date")) for v in yr.get("vacation_weeks", [])):
            continue
        if _global_holiday_on(cfg, date_str):
            continue
        dow = _DAY_NAMES[datetime.strptime(date_str, "%Y-%m-%d").weekday()]
        for sch in s.get("schedule", []):
            sch_type = sch.get("type", "C")
            key = (s["id"], date_str, sch_type, sch.get("id", ""))
            if sch.get("day") != dow or not _slot_applies_on_date(sch, date_str):
                continue
            if key in existing or (s["id"], date_str, sch_type) in legacy_existing:
                continue
            if not _slot_ended_for_today(sch, date_str, today, now_dt):
                continue
            d.setdefault("attendance", []).append({
                "id": _need("gen_id")(12), "date": date_str, "subject_id": s["id"],
                "type": sch_type, "slot_id": sch.get("id", ""),
                "event_label": f"{s['name']} {sch_type}{' ' + sch['part'] if sch.get('part') else ''} (auto)",
                "status": default_status, "minutes": _slot_minutes(sch),
                "note": "Auto-filled by default attendance mode", "created": _need("now_str")(),
            })
            existing.add(key)
            created += 1
    return created


def autofill_attendance_for_profile(name):
    """Auto-fill expected attendance for past scheduled lessons within academic years."""
    cfg = _need("load_config")(name)
    mode = cfg.get("attendance_default_mode", "manual")
    if mode not in ("mostly_present", "mostly_absent"):
        return 0
    default_status = "present" if mode == "mostly_present" else "absent"
    d = _need("load_data")(name)
    att = d.get("attendance", [])
    existing = {(r.get("subject_id"), r.get("date"), r.get("type"), r.get("slot_id", "")) for r in att}
    legacy_existing = {(r.get("subject_id"), r.get("date"), r.get("type")) for r in att if not r.get("slot_id")}
    years_by_id = {y["id"]: y for y in cfg.get("academic_years", [])}
    today = _need("today_str")()
    yesterday = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
    now_dt, created = datetime.now(), 0
    for s in cfg.get("subjects", []):
        yr = years_by_id.get(s.get("year_id", ""))
        if not s.get("archived") and yr and yr.get("start_date") and yr.get("end_date") and s.get("schedule"):
            created += _autofill_subject(cfg, yr, s, d, existing, legacy_existing, default_status, today, now_dt)
    if created:
        _need("save_data")(name, d)
    cfg["attendance_autofill_last_date"] = yesterday
    _need("save_config")(name, cfg)
    return created


@bp.route("/api/<name>/self_study", methods=["POST"])
def add_self_study(name):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    record_date = data.get("date", _need("today_str")())
    minutes = int(data.get("minutes", 0))
    d = _need("load_data")(name)
    record = {
        "id": _need("gen_id")(12), "date": record_date,
        "subject_id": data.get("subject_id", ""), "skill_id": data.get("skill_id", ""),
        "minutes": minutes, "difficulty": data.get("difficulty", 5),
        "status": data.get("status", "Done"), "note": data.get("note", ""),
        "grown_plant_id": _need("_resolve_growth_plant_id")(d),
        "created": _compute_focus_created(record_date, data.get("time"), minutes),
    }
    d["self_study"].append(record)
    cfg = _need("load_config")(name)
    _need("_log_self_study_gain")(cfg, d, record)
    _need("reconcile_nerds_ledger")(cfg, d)
    _need("save_data")(name, d)
    xp_m, nerds_m = _need("compute_plant_session_multipliers")(d, record)
    streak_cur, _ = _need("compute_streak")(d)
    t_xp_m, t_nerds_m = _need("compute_theme_session_multipliers")(cfg, record, streak_cur)
    xp = round(_need("compute_self_study_record_xp")(minutes, record["difficulty"], record["status"]) * xp_m * t_xp_m, 1)
    nerds = round(_need("compute_self_study_record_nerds")(minutes, record["difficulty"], record["status"]) * nerds_m * t_nerds_m, 1)
    return jsonify({"ok": True, "record": record, "xp_earned": xp, "nerds_earned": nerds})


@bp.route("/api/<name>/self_study/<rec_id>", methods=["PUT"])
def update_self_study(name, rec_id):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    d = _need("load_data")(name)
    updated = next((r for r in d["self_study"] if r["id"] == rec_id), None)
    if updated:
        updated.update(data)
        updated["modified"] = _need("now_str")()
        cfg = _need("load_config")(name)
        _need("_remove_ledger_entries")(d, "self_study", rec_id)
        _need("_log_self_study_gain")(cfg, d, updated)
        _need("reconcile_nerds_ledger")(cfg, d)
    _need("save_data")(name, d)
    return jsonify({"ok": True})


@bp.route("/api/<name>/self_study/<rec_id>", methods=["DELETE"])
def delete_self_study(name, rec_id):
    _need("ensure_profile")(name)
    d = _need("load_data")(name)
    removed = next((r for r in d["self_study"] if r["id"] == rec_id), None)
    d["self_study"] = [r for r in d["self_study"] if r["id"] != rec_id]
    if removed:
        _need("push_trash")(name, "self_study", removed)
        _need("_remove_ledger_entries")(d, "self_study", rec_id)
        _need("reconcile_nerds_ledger")(_need("load_config")(name), d)
    _need("save_data")(name, d)
    return jsonify({"ok": True, "undoable": bool(removed)})


@bp.route("/api/<name>/attendance", methods=["POST"])
def add_attendance(name):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    record = {
        "id": _need("gen_id")(12), "date": data.get("date", _need("today_str")()),
        "subject_id": data.get("subject_id", ""), "type": data.get("type", "C"),
        "slot_id": data.get("slot_id", ""), "event_label": data.get("event_label", ""),
        "status": data.get("status", "present"), "minutes": int(data.get("minutes", 0)),
        "note": data.get("note", ""), "created": _need("now_str")(),
    }
    d = _need("load_data")(name)
    d["attendance"] = [r for r in d["attendance"] if not (
        r.get("subject_id") == record["subject_id"] and r.get("date") == record["date"]
        and r.get("type") == record["type"]
        and (r.get("slot_id", "") == record["slot_id"] or (record["slot_id"] and not r.get("slot_id")))
    )]
    d["attendance"].append(record)
    _need("reconcile_nerds_ledger")(_need("load_config")(name), d)
    _need("save_data")(name, d)
    return jsonify({"ok": True, "record": record})


@bp.route("/api/<name>/attendance/<rec_id>", methods=["PUT"])
def update_attendance(name, rec_id):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    d = _need("load_data")(name)
    for r in d["attendance"]:
        if r["id"] == rec_id:
            r.update(data)
            r["modified"] = _need("now_str")()
            break
    _need("reconcile_nerds_ledger")(_need("load_config")(name), d)
    _need("save_data")(name, d)
    return jsonify({"ok": True})


@bp.route("/api/<name>/attendance/<rec_id>", methods=["DELETE"])
def delete_attendance(name, rec_id):
    _need("ensure_profile")(name)
    d = _need("load_data")(name)
    removed = next((r for r in d["attendance"] if r["id"] == rec_id), None)
    d["attendance"] = [r for r in d["attendance"] if r["id"] != rec_id]
    if removed:
        _need("push_trash")(name, "attendance", removed)
        _need("reconcile_nerds_ledger")(_need("load_config")(name), d)
    _need("save_data")(name, d)
    return jsonify({"ok": True, "undoable": bool(removed)})


@bp.route("/api/<name>/attendance/autofill", methods=["POST"])
def attendance_autofill(name):
    _need("ensure_profile")(name)
    return jsonify({"ok": True, "created": autofill_attendance_for_profile(name)})


@bp.route("/api/<name>/exams", methods=["POST"])
def add_exam(name):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    exam = {
        "id": _need("gen_id")(12), "year_id": data.get("year_id", ""),
        "subject_id": data.get("subject_id", ""), "name": data.get("name", ""),
        "date": data.get("date", _need("today_str")()), "start_time": data.get("start_time", "08:00"),
        "duration_minutes": int(data.get("duration_minutes", 120)),
        "status": data.get("status", "scheduled"), "note": data.get("note", ""),
        "score": _clamp_exam_score(data.get("score")), "ranking": data.get("ranking"),
        "max_score": data.get("max_score", 20), "notes": data.get("notes", ""),
        "created": _need("now_str")(),
    }
    d = _need("load_data")(name)
    d["exams"].append(exam)
    _need("reconcile_nerds_ledger")(_need("load_config")(name), d)
    _need("save_data")(name, d)
    return jsonify({"ok": True, "exam": exam})


@bp.route("/api/<name>/exams/<exam_id>", methods=["PUT"])
def update_exam(name, exam_id):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    d = _need("load_data")(name)
    for e in d["exams"]:
        if e["id"] == exam_id:
            e.update(data)
            if "score" in data and e.get("score") is not None:
                e["score"] = _clamp_exam_score(e["score"])
            e["modified"] = _need("now_str")()
            break
    _need("reconcile_nerds_ledger")(_need("load_config")(name), d)
    _need("save_data")(name, d)
    return jsonify({"ok": True})


@bp.route("/api/<name>/exams/<exam_id>", methods=["DELETE"])
def delete_exam(name, exam_id):
    _need("ensure_profile")(name)
    d = _need("load_data")(name)
    removed = next((e for e in d["exams"] if e["id"] == exam_id), None)
    d["exams"] = [e for e in d["exams"] if e["id"] != exam_id]
    if removed:
        _need("push_trash")(name, "exams", removed)
        _need("reconcile_nerds_ledger")(_need("load_config")(name), d)
    _need("save_data")(name, d)
    return jsonify({"ok": True, "undoable": bool(removed)})


@bp.route("/api/<name>/events", methods=["POST"])
def add_event(name):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    event = {
        "id": _need("gen_id")(12), "date": data.get("date", _need("today_str")()),
        "name": data.get("name", ""), "type": data.get("type", "meeting"),
        "start_time": data.get("start_time", ""), "end_time": data.get("end_time", ""),
        "minutes": int(data.get("minutes", 0)), "status": data.get("status", "scheduled"),
        "note": data.get("note", ""), "created": _need("now_str")(),
    }
    d = _need("load_data")(name)
    d["events"].append(event)
    _need("save_data")(name, d)
    return jsonify({"ok": True, "event": event})


@bp.route("/api/<name>/events/<event_id>", methods=["PUT"])
def update_event(name, event_id):
    _need("ensure_profile")(name)
    data = request.get_json(force=True)
    d = _need("load_data")(name)
    for e in d["events"]:
        if e["id"] == event_id:
            e.update(data)
            e["modified"] = _need("now_str")()
            break
    _need("save_data")(name, d)
    return jsonify({"ok": True})


@bp.route("/api/<name>/events/<event_id>", methods=["DELETE"])
def delete_event(name, event_id):
    _need("ensure_profile")(name)
    d = _need("load_data")(name)
    d["events"] = [e for e in d["events"] if e["id"] != event_id]
    _need("save_data")(name, d)
    return jsonify({"ok": True})
