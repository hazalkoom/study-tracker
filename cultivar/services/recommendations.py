"""Smart recommendations, ML score prediction, and spaced-repetition insights."""
import math
from collections import defaultdict
from datetime import datetime

from cultivar.catalogs.balance import (
    REC_ATTENDANCE_RATE_WARNING_PCT,
    REC_COLD_START_MIN_DIFFICULTY,
    REC_COLD_START_STUDY_RATIO,
    REC_MAX_RECOMMENDATIONS_SHOWN,
    REC_MIN_EXAM_HISTORY_FOR_ML,
    REC_NO_UPCOMING_EXAM_MIN_DIFFICULTY,
    REC_NO_UPCOMING_EXAM_SCORE_THRESHOLD,
    REC_PREDICTED_SCORE_SOON_DAYS,
    REC_PREDICTED_SCORE_SOON_THRESHOLD,
    REC_PREDICTED_SCORE_WARNING,
    REC_PREDICTED_SCORE_WARNING_URGENT,
    REC_SOON_MULTIPLIER_WITHIN_14_DAYS,
    REC_SOON_MULTIPLIER_WITHIN_7_DAYS,
    REC_SPACED_REPETITION_BASE_INTERVAL_DAYS,
    REC_SPACED_REPETITION_MIN_INTERVAL_DAYS,
)


def _today_str():
    return datetime.now().strftime("%Y-%m-%d")


def pearson_correlation(x, y):
    """Compute Pearson correlation between two lists of numbers."""
    n = len(x)
    if n < 2:
        return None
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    numerator = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    denom_x = math.sqrt(sum((xi - mean_x) ** 2 for xi in x))
    denom_y = math.sqrt(sum((yi - mean_y) ** 2 for yi in y))
    if denom_x == 0 or denom_y == 0:
        return None
    return round(numerator / (denom_x * denom_y), 3)


def _subject_study_stats(d, subjects):
    minutes = defaultdict(float)
    difficulty = defaultdict(list)
    daily_minutes = defaultdict(lambda: defaultdict(float))
    for r in d.get("self_study", []):
        sid = r.get("subject_id", "")
        if sid not in subjects:
            continue
        mins = r.get("minutes", 0)
        minutes[sid] += mins
        difficulty[sid].append(r.get("difficulty", 5))
        date = r.get("date", "")
        if date:
            daily_minutes[sid][date] += mins
    return minutes, difficulty, daily_minutes


def _subject_attendance_and_exams(d, subjects):
    att_status = defaultdict(list)
    for r in d.get("attendance", []):
        sid = r.get("subject_id", "")
        if sid in subjects:
            att_status[sid].append(1 if r.get("status", "present") == "present" else 0)
    exam_scores = defaultdict(list)
    for e in d.get("exams", []):
        sid = e.get("subject_id", "")
        score = e.get("score")
        if sid in subjects and score is not None:
            exam_scores[sid].append(score)
    return att_status, exam_scores


def _daily_consistency(daily_dict):
    vals = list(daily_dict.values()) if daily_dict else [0]
    if len(vals) <= 1:
        return 0
    mean_daily = sum(vals) / len(vals)
    variance = sum((v - mean_daily) ** 2 for v in vals) / len(vals)
    return math.sqrt(variance)


def compute_ml_features(name, cfg, d):
    """Per-subject aggregate stats + normalized vector for similarity insights."""
    subjects = {s["id"]: s for s in cfg.get("subjects", [])}
    study_mins, study_diff, daily_mins = _subject_study_stats(d, subjects)
    att_status, exam_scores = _subject_attendance_and_exams(d, subjects)

    features = {}
    for sid, s in subjects.items():
        total = study_mins.get(sid, 0)
        diffs = study_diff.get(sid, [])
        avg_diff = sum(diffs) / len(diffs) if diffs else 0
        att = att_status.get(sid, [])
        att_rate = sum(att) / len(att) if att else 0
        scores = exam_scores.get(sid, [])
        avg_score = sum(scores) / len(scores) if scores else 0
        consistency = _daily_consistency(daily_mins.get(sid, {}))
        features[sid] = {
            "name": s["name"],
            "total_self_study_minutes": total,
            "avg_difficulty": avg_diff,
            "attendance_rate": att_rate,
            "avg_score": avg_score,
            "study_consistency": consistency,
            "vector": [total, avg_diff, att_rate * 100, avg_score * 5, consistency],
        }
    return features


def _attendance_rate_until(d, sid, exam_date):
    att = []
    for r in d.get("attendance", []):
        rdate = r.get("date", "")
        if r.get("subject_id") == sid and rdate and rdate <= exam_date:
            st = r.get("status")
            att.append(1 if st == "present" else (0.5 if st == "partial" else 0))
    return sum(att) / len(att) if att else 0.5


def build_exam_training_data(cfg, d):
    """Build (X, y) feature/score pairs from past graded exams."""
    subjects = {s["id"]: s for s in cfg.get("subjects", [])}
    X, y = [], []
    for e in d.get("exams", []):
        score = e.get("score")
        sid = e.get("subject_id", "")
        if score is None or sid not in subjects:
            continue
        exam_date = e.get("date", "")
        mins, diffs = 0.0, []
        for r in d.get("self_study", []):
            rdate = r.get("date", "")
            if r.get("subject_id") == sid and rdate and rdate <= exam_date:
                mins += r.get("minutes", 0)
                diffs.append(r.get("difficulty", 5))
        avg_diff = sum(diffs) / len(diffs) if diffs else subjects[sid].get("difficulty", 5)
        X.append([mins, avg_diff, _attendance_rate_until(d, sid, exam_date)])
        y.append(score)
    return X, y


class _LinearScoreModel:
    """Lightweight OLS linear predictor replacing sklearn.linear_model.LinearRegression."""

    def __init__(self, coef, intercept):
        self.coef_ = coef
        self.intercept_ = float(intercept)

    def predict(self, X):
        import numpy as np
        return np.asarray(X, dtype=float) @ self.coef_ + self.intercept_


def _fit_score_model(X_train, y_train):
    """Fit a linear regression (effort -> exam score) using pure NumPy OLS."""
    if len(X_train) < REC_MIN_EXAM_HISTORY_FOR_ML:
        return None
    try:
        import numpy as np
        X_arr = np.asarray(X_train, dtype=float)
        y_arr = np.asarray(y_train, dtype=float)
        design = np.column_stack([X_arr, np.ones(len(X_arr), dtype=float)])
        weights, _, _, _ = np.linalg.lstsq(design, y_arr, rcond=None)
        return _LinearScoreModel(weights[:-1], weights[-1])
    except Exception:
        return None


def _next_upcoming_exam(d, sid, today):
    upcoming = sorted(
        [
            e for e in d.get("exams", [])
            if e.get("subject_id") == sid and e.get("status") == "scheduled" and e.get("date", "") >= today
        ],
        key=lambda e: e.get("date", ""),
    )
    if not upcoming:
        return None, None
    next_exam = upcoming[0]
    try:
        days_until = (datetime.strptime(next_exam["date"], "%Y-%m-%d") - datetime.strptime(today, "%Y-%m-%d")).days
    except Exception:
        days_until = None
    return next_exam, days_until


def _build_ml_urgency_rec(model, sname, mins, diff, att_rate, next_exam, days_until):
    import numpy as np
    predicted = max(0.0, min(20.0, float(model.predict(np.array([[mins, diff, att_rate]]))[0])))
    soon_mult = (
        REC_SOON_MULTIPLIER_WITHIN_7_DAYS if (days_until is not None and days_until <= 7)
        else (REC_SOON_MULTIPLIER_WITHIN_14_DAYS if (days_until is not None and days_until <= 14) else 1.0)
    )
    urgency = (20 - predicted) * (diff / 10) * soon_mult
    if next_exam is not None and (
        predicted < REC_PREDICTED_SCORE_WARNING
        or (days_until is not None and days_until <= REC_PREDICTED_SCORE_SOON_DAYS and predicted < REC_PREDICTED_SCORE_SOON_THRESHOLD)
    ):
        when = f" in {days_until} day{'s' if days_until != 1 else ''}" if days_until is not None else ""
        return {
            "type": "warning" if predicted < REC_PREDICTED_SCORE_WARNING_URGENT else "info",
            "source": "ml_predictive",
            "urgency": round(urgency, 2),
            "msg": (
                f"{sname}: at your current pace ({mins // 60:.0f}h logged, difficulty {diff}/10), "
                f"you're predicted around {predicted:.1f}/20 on \u201c{next_exam.get('name', 'the exam')}\u201d{when}. "
                f"Consider prioritizing this one."
            ),
        }
    if next_exam is None and predicted < REC_NO_UPCOMING_EXAM_SCORE_THRESHOLD and diff >= REC_NO_UPCOMING_EXAM_MIN_DIFFICULTY:
        return {
            "type": "info",
            "source": "ml_predictive",
            "urgency": round((20 - predicted) * (diff / 10) * 0.6, 2),
            "msg": (
                f"{sname}: based on your study pattern so far, your projected performance "
                f"({predicted:.1f}/20) is on the low side for a difficulty {diff}/10 subject."
            ),
        }
    return None


def _build_cold_start_rec(sname, mins, diff, avg_minutes_all, next_exam, days_until):
    if next_exam is None or diff < REC_COLD_START_MIN_DIFFICULTY or mins >= avg_minutes_all * REC_COLD_START_STUDY_RATIO:
        return None
    when = f", with \u201c{next_exam.get('name', 'an exam')}\u201d in {days_until} day{'s' if days_until != 1 else ''}" if days_until is not None else ""
    return {
        "type": "warning",
        "source": "heuristic",
        "urgency": round((diff / 10) * max(1.0, (avg_minutes_all - mins) / 60), 2),
        "msg": (
            f"{sname} is rated difficulty {diff}/10 and you've logged less study time than "
            f"most of your other subjects ({mins // 60:.0f}h){when}. Not enough exam history yet "
            f"for a precise prediction - logging a few scored exams will sharpen this."
        ),
    }


def get_urgency_recommendations(cfg, d, ml_enabled=True):
    """Rank subjects by predicted score shortfall or self-relative cold-start urgency."""
    subjects = {s["id"]: s for s in cfg.get("subjects", [])}
    if not subjects:
        return []
    model = _fit_score_model(*build_exam_training_data(cfg, d)) if ml_enabled else None
    today = _today_str()
    per_sub_mins = {
        sid: sum(r.get("minutes", 0) for r in d.get("self_study", []) if r.get("subject_id") == sid)
        for sid in subjects
    }
    avg_mins_all = sum(per_sub_mins.values()) / len(per_sub_mins) if per_sub_mins else 0

    recs = []
    for sid, s in subjects.items():
        diff = s.get("difficulty", 5)
        mins = per_sub_mins.get(sid, 0)
        att_list = [
            1 if r.get("status") == "present" else (0.5 if r.get("status") == "partial" else 0)
            for r in d.get("attendance", []) if r.get("subject_id") == sid
        ]
        att_rate = (sum(att_list) / len(att_list)) if att_list else 0.5
        next_exam, days_until = _next_upcoming_exam(d, sid, today)
        rec = (
            _build_ml_urgency_rec(model, s["name"], mins, diff, att_rate, next_exam, days_until)
            if model is not None
            else _build_cold_start_rec(s["name"], mins, diff, avg_mins_all, next_exam, days_until)
        )
        if rec:
            recs.append(rec)
    recs.sort(key=lambda r: r.get("urgency", 0), reverse=True)
    return recs


def _euclidean_knn(X_norm, k):
    """Return (distances, indices) of the k nearest Euclidean neighbors per row."""
    import numpy as np
    diff = X_norm[:, None, :] - X_norm[None, :, :]
    dist_matrix = np.sqrt(np.sum(diff * diff, axis=2))
    indices = np.argsort(dist_matrix, axis=1, kind="stable")[:, :k]
    distances = np.take_along_axis(dist_matrix, indices, axis=1)
    return distances, indices


def get_pattern_insights(cfg, d):
    """Suggest subjects similar to better-studied subjects in the user's history."""
    features = compute_ml_features("", cfg, d)
    if len(features) < 2:
        return []
    try:
        import numpy as np
    except Exception:
        return []
    subject_ids = list(features.keys())
    X = np.array([features[sid]["vector"] for sid in subject_ids], dtype=float)
    stds = X.std(axis=0)
    stds[stds == 0] = 1
    X_norm = (X - X.mean(axis=0)) / stds
    n_neighbors = min(3, len(subject_ids) - 1)
    if n_neighbors < 1:
        return []
    distances, indices = _euclidean_knn(X_norm, n_neighbors + 1)
    recs = []
    for i, sid in enumerate(subject_ids):
        feat = features[sid]
        for j_idx in range(1, len(indices[i])):
            nfeat = features[subject_ids[indices[i][j_idx]]]
            dist = distances[i][j_idx]
            if dist > 0 and nfeat["total_self_study_minutes"] > feat["total_self_study_minutes"] * 1.3:
                recs.append({
                    "type": "info",
                    "source": "ml_pattern",
                    "urgency": round(1 / (1 + dist), 3),
                    "msg": f"{feat['name']} is similar to {nfeat['name']} in your history, but you've studied {nfeat['name']} more. Consider more time on {feat['name']}.",
                })
    return recs


def get_spaced_repetition_recs(cfg, d):
    """Suggest revisiting subjects/skills not studied recently, scaled to difficulty."""
    today = datetime.strptime(_today_str(), "%Y-%m-%d")
    last_studied = {}
    for r in d.get("self_study", []):
        if r.get("status") not in ("Done", "Partial"):
            continue
        key = ("s", r["subject_id"]) if r.get("subject_id") else (("k", r["skill_id"]) if r.get("skill_id") else None)
        if key and r.get("date") and (key not in last_studied or r["date"] > last_studied[key]):
            last_studied[key] = r["date"]
    items = [("s", s["id"], s["name"], s.get("difficulty", 5)) for s in cfg.get("subjects", [])]
    items += [("k", s["id"], s["name"], s.get("difficulty", 5)) for s in cfg.get("skills", [])]
    recs = []
    for kind, iid, name, diff in items:
        if (kind, iid) not in last_studied:
            continue
        try:
            days_since = (today - datetime.strptime(last_studied[(kind, iid)], "%Y-%m-%d")).days
        except Exception:
            continue
        interval = max(REC_SPACED_REPETITION_MIN_INTERVAL_DAYS, REC_SPACED_REPETITION_BASE_INTERVAL_DAYS - diff)
        if days_since > interval:
            recs.append({
                "type": "info",
                "source": "spaced_repetition",
                "urgency": round((days_since - interval) / 5.0, 2),
                "msg": f"You haven't studied {name} in {days_since} days - a quick review session could help retention (difficulty {diff}/10).",
            })
    return recs


def _live_cfg(cfg):
    """Config view without archived subjects/skills."""
    live = dict(cfg)
    live["subjects"] = [x for x in cfg.get("subjects", []) if not x.get("archived")]
    live["skills"] = [x for x in cfg.get("skills", []) if not x.get("archived")]
    return live


def _attendance_policy_recs(cfg, d):
    events = defaultdict(int)
    present = defaultdict(int)
    for r in d.get("attendance", []):
        if r.get("status") == "teacher_absent":
            continue
        sid = r.get("subject_id", "")
        events[sid] += 1
        if r.get("status") == "present":
            present[sid] += 1
    recs = []
    for s in cfg.get("subjects", []):
        total = events.get(s["id"], 0)
        if total > 0:
            rate = present.get(s["id"], 0) / total * 100
            if rate < REC_ATTENDANCE_RATE_WARNING_PCT:
                recs.append({
                    "type": "warning",
                    "source": "heuristic",
                    "urgency": round((REC_ATTENDANCE_RATE_WARNING_PCT - rate) / 10, 2),
                    "msg": f"Attendance for {s['name']} is {rate:.0f}% - below the {REC_ATTENDANCE_RATE_WARNING_PCT}% threshold.",
                })
    return recs


def get_recommendations(cfg, d):
    """Single entry point for all Smart Recommendations."""
    cfg = _live_cfg(cfg)
    ml_enabled = cfg.get("ml_prediction_enabled", True)
    recs = get_urgency_recommendations(cfg, d, ml_enabled=ml_enabled)
    recs += _attendance_policy_recs(cfg, d)

    studied_ids = {r.get("subject_id") for r in d.get("self_study", []) if r.get("subject_id")}
    for s in cfg.get("subjects", []):
        if s["id"] not in studied_ids:
            recs.append({"type": "info", "source": "heuristic", "urgency": 0.1, "msg": f"You haven't logged any focus time for {s['name']} yet."})

    if ml_enabled:
        recs += get_pattern_insights(cfg, d)
    recs += get_spaced_repetition_recs(cfg, d)
    recs.sort(key=lambda r: r.get("urgency", 0), reverse=True)
    return recs[:REC_MAX_RECOMMENDATIONS_SHOWN]
