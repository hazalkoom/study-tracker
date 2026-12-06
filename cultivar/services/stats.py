"""Pure-Python statistics aggregation service for Cultivar."""
from collections import defaultdict
from datetime import datetime

from cultivar.catalogs.balance import TIERS
from cultivar.services.recommendations import (
    _fit_score_model,
    build_exam_training_data,
    get_recommendations,
    pearson_correlation,
)

_DOW_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _focus_stats(d, subjects, skills):
    by_subject, by_date, diff_sum, diff_cnt = {}, {}, {}, {}
    total_minutes = 0
    status_counts = {"Done": 0, "Partial": 0, "Skipped": 0}
    for r in d.get("self_study", []):
        sid = r.get("subject_id", "")
        sname = f"[Skill] {skills.get(r['skill_id'], {}).get('name', 'Unknown')}" if r.get("skill_id") else (
            subjects.get(sid, {}).get("name", "Unknown") if sid else ""
        )
        mins = r.get("minutes", 0)
        total_minutes += mins
        by_subject[sname] = by_subject.get(sname, 0) + mins
        date = r.get("date", "")
        by_date[date] = by_date.get(date, 0) + mins
        status = r.get("status", "Done")
        status_counts[status] = status_counts.get(status, 0) + 1
        diff_sum[sname] = diff_sum.get(sname, 0) + r.get("difficulty", 5)
        diff_cnt[sname] = diff_cnt.get(sname, 0) + 1
    return {
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60, 1),
        "total_sessions": len(d.get("self_study", [])),
        "by_subject": by_subject,
        "by_date": by_date,
        "status_counts": status_counts,
        "avg_difficulty": {k: round(diff_sum[k] / v, 1) for k, v in diff_cnt.items()},
    }


def _attendance_stats(d, subjects):
    present = partial = absent = teacher_absent = 0
    minutes_by_subject = {}
    by_type = {"C": 0, "TD": 0, "TP": 0}
    for r in d.get("attendance", []):
        sname = subjects.get(r.get("subject_id", ""), {}).get("name", "Unknown")
        status, atype, mins = r.get("status", "present"), r.get("type", "C"), r.get("minutes", 0)
        if status in ("present", "partial"):
            if status == "present":
                present += 1
            else:
                partial += 1
            minutes_by_subject[sname] = minutes_by_subject.get(sname, 0) + mins
            by_type[atype] = by_type.get(atype, 0) + mins
        elif status == "teacher_absent":
            teacher_absent += 1
        else:
            absent += 1
    return {
        "present": present,
        "partial": partial,
        "absent": absent,
        "teacher_absent": teacher_absent,
        "total_events": present + partial + absent,
        "minutes_by_subject": minutes_by_subject,
        "by_type": by_type,
    }


def _exam_stats(d, subjects):
    exams = d.get("exams", [])
    by_subject, scores_by_subject, all_scores = {}, {}, []
    done = missed = 0
    for e in exams:
        sname = subjects.get(e.get("subject_id", ""), {}).get("name", "Unknown")
        by_subject[sname] = by_subject.get(sname, 0) + 1
        st = e.get("status")
        done += int(st == "done")
        missed += int(st == "missed")
        if e.get("score") is not None:
            scores_by_subject.setdefault(sname, []).append(e["score"])
            all_scores.append(e["score"])
    exams_summary = {"total": len(exams), "done": done, "missed": missed, "by_subject": by_subject}
    return exams_summary, scores_by_subject, all_scores


def _score_study_correlation(d, name_to_id, exam_scores_by_subject):
    corr_map = {}
    for sname in exam_scores_by_subject:
        sid = name_to_id.get(sname)
        if not sid:
            continue
        date_scores = {
            e.get("date", ""): e["score"]
            for e in d.get("exams", [])
            if e.get("subject_id") == sid and e.get("score") is not None
        }
        study_mins, score_vals = [], []
        for r in d.get("self_study", []):
            rdate = r.get("date", "")
            if r.get("subject_id") == sid and rdate in date_scores:
                study_mins.append(r.get("minutes", 0))
                score_vals.append(date_scores[rdate])
        if len(study_mins) >= 2 and len(score_vals) >= 2:
            corr = pearson_correlation(study_mins, score_vals)
            if corr is not None:
                corr_map[sname] = corr
    return corr_map


def _attendance_score_impact(d, name_to_id, exam_scores_by_subject):
    att_lookup = {
        (r.get("subject_id"), r.get("date", ""), r.get("status"))
        for r in d.get("attendance", [])
    }
    impact = {}
    for sname in exam_scores_by_subject:
        sid = name_to_id.get(sname)
        if not sid:
            continue
        when_present, when_absent = [], []
        for e in d.get("exams", []):
            if e.get("subject_id") != sid or e.get("score") is None:
                continue
            edate = e.get("date", "")
            if (sid, edate, "present") in att_lookup:
                when_present.append(e["score"])
            elif (sid, edate, "absent") in att_lookup:
                when_absent.append(e["score"])
        if when_present or when_absent:
            avg_p = round(sum(when_present) / len(when_present), 2) if when_present else None
            avg_a = round(sum(when_absent) / len(when_absent), 2) if when_absent else None
            impact[sname] = {
                "avg_score_when_present": avg_p,
                "avg_score_when_absent": avg_a,
                "present_count": len(when_present),
                "absent_count": len(when_absent),
                "difference": round(avg_p - avg_a, 2) if avg_p is not None and avg_a is not None else None,
            }
    return impact


def _by_day_of_week(d):
    by_dow = {n: 0 for n in _DOW_NAMES}
    for r in d.get("self_study", []):
        if r.get("status") == "Done" and r.get("date"):
            try:
                by_dow[_DOW_NAMES[datetime.strptime(r["date"], "%Y-%m-%d").weekday()]] += r.get("minutes", 0)
            except Exception:
                pass
    return by_dow


def _predicted_vs_actual(cfg, d):
    if not cfg.get("ml_prediction_enabled", True):
        return []
    X_train, y_train = build_exam_training_data(cfg, d)
    model = _fit_score_model(X_train, y_train)
    if model is None:
        return []
    import numpy as np
    preds = model.predict(np.array(X_train))
    return [
        {"actual": actual, "predicted": round(max(0, min(20, float(pred))), 2)}
        for actual, pred in zip(y_train, preds)
    ]


def _xp_over_time(d):
    xp_by_date = defaultdict(float)
    for r in d.get("self_study", []):
        if r.get("date"):
            mult = 1.0 if r.get("status") == "Done" else (0.5 if r.get("status") == "Partial" else 0.0)
            xp_by_date[r["date"]] += r.get("minutes", 0) * (1 + r.get("difficulty", 5) / 20.0) * mult
    for r in d.get("attendance", []):
        if r.get("date"):
            xp_by_date[r["date"]] += 8 if r.get("status") == "present" else (4 if r.get("status") == "partial" else 0)
    for e in d.get("exams", []):
        if e.get("date") and e.get("status") == "done":
            score = e.get("score")
            xp_by_date[e["date"]] += 20 + ((score / 20.0) * 30 if score is not None else 0)
    running, out = 0.0, []
    for dt in sorted(xp_by_date):
        running += xp_by_date[dt]
        out.append({"date": dt, "cumulative_xp": round(running, 1)})
    return out


def _badge_tier_counts(d, compute_badge_progress):
    badges_list, _ = compute_badge_progress(d)
    counts = {t: 0 for t in TIERS}
    for b in badges_list:
        if b["tier_name"]:
            counts[b["tier_name"]] += 1
    return counts


def compute_stats_payload(cfg, d, compute_badge_progress, compute_mastery):
    """Build the full /api/<name>/stats JSON payload."""
    subjects = {s["id"]: s for s in cfg.get("subjects", [])}
    skills = {s["id"]: s for s in cfg.get("skills", [])}
    name_to_id = {s["name"]: sid for sid, s in subjects.items()}

    self_study = _focus_stats(d, subjects, skills)
    attendance = _attendance_stats(d, subjects)
    exams_summary, scores_by_subject, all_scores = _exam_stats(d, subjects)
    mastery_list, _ = compute_mastery(cfg, d)

    diff_vs_score = [
        {"difficulty": subjects[e.get("subject_id", "")]["difficulty"], "score": e["score"], "subject": subjects[e.get("subject_id", "")]["name"]}
        for e in d.get("exams", [])
        if e.get("score") is not None and subjects.get(e.get("subject_id", ""), {}).get("difficulty") is not None
    ]

    return {
        "self_study": self_study,
        "attendance": attendance,
        "exams": exams_summary,
        "exam_scores": {
            "by_subject": scores_by_subject,
            "avg_score": round(sum(all_scores) / len(all_scores), 2) if all_scores else None,
            "highest": max(all_scores) if all_scores else None,
            "lowest": min(all_scores) if all_scores else None,
            "score_vs_study_correlation": _score_study_correlation(d, name_to_id, scores_by_subject),
        },
        "attendance_score_impact": _attendance_score_impact(d, name_to_id, scores_by_subject),
        "by_day_of_week": _by_day_of_week(d),
        "difficulty_vs_score": diff_vs_score,
        "predicted_vs_actual": _predicted_vs_actual(cfg, d),
        "xp_over_time": _xp_over_time(d),
        "time_allocation": {
            "self_study": self_study["total_minutes"],
            "attendance": sum(attendance["minutes_by_subject"].values()),
            "events": sum(e.get("minutes", 0) for e in d.get("events", [])),
        },
        "badge_tier_counts": _badge_tier_counts(d, compute_badge_progress),
        "mastery": mastery_list,
        "events": {
            "total": len(d.get("events", [])),
            "done": sum(1 for e in d.get("events", []) if e.get("status") == "done"),
        },
        "recommendations": get_recommendations(cfg, d),
    }
