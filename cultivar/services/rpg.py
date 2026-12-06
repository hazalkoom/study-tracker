"""Pure-Python RPG progression service: streaks, badges, mastery, quests, and titles."""
from collections import defaultdict
from datetime import datetime

from cultivar.catalogs.balance import (
    BADGE_COMEBACK_GAP_DAYS,
    BADGE_DEFS,
    BADGE_EARLY_BIRD_HOUR_CUTOFF,
    BADGE_EXAM_ACE_MIN_SCORE,
    BADGE_MARATHON_MIN_MINUTES,
    BADGE_NIGHT_OWL_EARLY_MORNING_CUTOFF,
    BADGE_NIGHT_OWL_HOUR_CUTOFF,
    BADGE_WEEKEND_WEEKDAY_CUTOFF,
    LOGIN_XP_DAILY,
    LOGIN_XP_STREAK_BONUS,
    LOGIN_XP_STREAK_BONUS_EVERY,
    MASTERY_MINUTE_THRESHOLDS,
    MASTERY_TIER_XP,
    QUEST_ATTENDANCE3_MIN_LOGGED,
    QUEST_DAYS3_MIN_DAYS,
    QUEST_DEFS,
    QUEST_HOURS5_MIN_HOURS,
    QUEST_VARIETY2_MIN_ITEMS,
    TIERS,
    TIER_XP,
    TITLE_TIERS,
)


def _today_str():
    return datetime.now().strftime("%Y-%m-%d")


def _week_key(date_str):
    try:
        y, w, _ = datetime.strptime(date_str, "%Y-%m-%d").isocalendar()
        return f"{y}-W{w:02d}"
    except Exception:
        return None


def _best_run(sorted_unique_dates):
    if not sorted_unique_dates:
        return 0
    try:
        objs = [datetime.strptime(x, "%Y-%m-%d").date() for x in sorted_unique_dates]
    except Exception:
        return 0
    best = run = 1
    for i in range(1, len(objs)):
        run = run + 1 if (objs[i] - objs[i - 1]).days == 1 else 1
        best = max(best, run)
    return best


def compute_streak(d):
    """Return (current_streak_days, best_streak_days) from Done self_study dates."""
    done_dates = sorted({
        r.get("date") for r in d.get("self_study", [])
        if r.get("status") == "Done" and r.get("date")
    })
    if not done_dates:
        return 0, 0
    try:
        date_objs = [datetime.strptime(x, "%Y-%m-%d").date() for x in done_dates]
    except Exception:
        return 0, 0
    best = _best_run(done_dates)
    try:
        today = datetime.strptime(_today_str(), "%Y-%m-%d").date()
    except Exception:
        today = date_objs[-1]
    if (today - date_objs[-1]).days > 1:
        return 0, best
    current = 1
    i = len(date_objs) - 1
    while i > 0 and (date_objs[i] - date_objs[i - 1]).days == 1:
        current += 1
        i -= 1
    return current, best


def _tier_progress(value, thresholds):
    """Return (tier_index reached or -1, xp earned, next threshold or None)."""
    reached, xp = -1, 0
    for i, t in enumerate(thresholds):
        if value >= t:
            reached = i
            xp += TIER_XP[i]
        else:
            break
    nxt = thresholds[reached + 1] if reached + 1 < len(thresholds) else None
    return reached, xp, nxt


def compute_activity_totals(d):
    """Aggregate activity_log minutes by kind and per page."""
    music_minutes = video_minutes = app_minutes = 0.0
    by_page = defaultdict(float)
    for e in d.get("activity_log", []):
        mins, kind = e.get("minutes", 0), e.get("kind")
        if kind == "music":
            music_minutes += mins
        elif kind == "video":
            video_minutes += mins
        elif kind == "page":
            app_minutes += mins
            if e.get("page"):
                by_page[e["page"]] += mins
    return {
        "music_minutes": music_minutes,
        "video_minutes": video_minutes,
        "app_minutes": app_minutes,
        "by_page": dict(by_page),
    }


def _hour_of(ts_created):
    try:
        return int(ts_created[11:13])
    except Exception:
        return None


def _badge_session_metrics(done):
    early = night = marathon = weekend = comeback = 0
    variety_ids = set()
    for r in done:
        h = _hour_of(r.get("created", ""))
        if h is not None:
            early += int(h < BADGE_EARLY_BIRD_HOUR_CUTOFF)
            night += int(h >= BADGE_NIGHT_OWL_HOUR_CUTOFF or h < BADGE_NIGHT_OWL_EARLY_MORNING_CUTOFF)
        marathon += int(r.get("minutes", 0) >= BADGE_MARATHON_MIN_MINUTES)
        try:
            weekend += int(datetime.strptime(r.get("date", ""), "%Y-%m-%d").weekday() >= BADGE_WEEKEND_WEEKDAY_CUTOFF)
        except Exception:
            pass
        if r.get("subject_id"):
            variety_ids.add(("s", r["subject_id"]))
        if r.get("skill_id"):
            variety_ids.add(("k", r["skill_id"]))
    dates = sorted({r.get("date") for r in done if r.get("date")})
    for i in range(1, len(dates)):
        try:
            gap = (datetime.strptime(dates[i], "%Y-%m-%d") - datetime.strptime(dates[i - 1], "%Y-%m-%d")).days
            comeback += int(gap >= BADGE_COMEBACK_GAP_DAYS)
        except Exception:
            pass
    return early, night, marathon, weekend, len(variety_ids), comeback


def _badge_values(d, done):
    early, night, marathon, weekend, variety, comeback = _badge_session_metrics(done)
    weeks_study = {_week_key(r.get("date", "")) for r in done}
    weeks_att = {_week_key(r.get("date", "")) for r in d.get("attendance", [])}
    _, best_streak = compute_streak(d)
    activity = compute_activity_totals(d)
    return {
        "hours": sum(r.get("minutes", 0) for r in done),
        "streak": best_streak,
        "early_bird": early,
        "night_owl": night,
        "attendance": sum(1 for r in d.get("attendance", []) if r.get("status") == "present"),
        "exam_ace": sum(1 for e in d.get("exams", []) if e.get("score") is not None and e.get("score", 0) >= BADGE_EXAM_ACE_MIN_SCORE),
        "comeback": comeback,
        "well_rounded": len((weeks_study & weeks_att) - {None}),
        "variety": variety,
        "weekend": weekend,
        "marathon": marathon,
        "login_streak": _best_run(sorted(set(d.get("logins", [])))),
        "music_time": round(activity["music_minutes"]),
        "video_time": round(activity["video_minutes"]),
        "app_time": round(activity["app_minutes"]),
    }


def compute_badge_progress(d):
    """Return (badge_list, total_badge_xp) for all defined badges."""
    done = [r for r in d.get("self_study", []) if r.get("status") == "Done"]
    values = _badge_values(d, done)
    badges, total_xp = [], 0
    for b in BADGE_DEFS:
        thresholds = b.get("thresholds_min") or b.get("thresholds_count") or b.get("thresholds_days")
        value = values[b["id"]]
        tier_idx, xp, nxt = _tier_progress(value, thresholds)
        total_xp += xp
        badges.append({
            "id": b["id"],
            "label": b["label"],
            "icon": b["icon"],
            "value": value,
            "tier_index": tier_idx,
            "tier_name": TIERS[tier_idx] if tier_idx >= 0 else None,
            "next_threshold": nxt,
            "max_tier": tier_idx == len(thresholds) - 1,
        })
    return badges, total_xp


def _mastery_entries(kind, items, minutes_map, allow_archived=True):
    entries, total_xp = [], 0
    for item in items:
        mins = minutes_map.get(item["id"], 0)
        tier_idx, _, nxt = _tier_progress(mins, MASTERY_MINUTE_THRESHOLDS)
        xp = sum(MASTERY_TIER_XP[: tier_idx + 1]) if tier_idx >= 0 else 0
        total_xp += xp
        suffix = " (archived)" if allow_archived and item.get("archived") else ""
        entries.append({
            "type": kind,
            "id": item["id"],
            "name": item["name"] + suffix,
            "minutes": mins,
            "tier_index": tier_idx,
            "tier_name": TIERS[tier_idx] if tier_idx >= 0 else None,
            "next_threshold": nxt,
        })
    return entries, total_xp


def compute_mastery(cfg, d):
    """Compute per-subject, per-skill, and per-category mastery tiers + XP."""
    mins_sub, mins_skill = defaultdict(float), defaultdict(float)
    for r in d.get("self_study", []):
        if r.get("status") != "Done":
            continue
        if r.get("subject_id"):
            mins_sub[r["subject_id"]] += r.get("minutes", 0)
        if r.get("skill_id"):
            mins_skill[r["skill_id"]] += r.get("minutes", 0)
    mins_cat = defaultdict(float)
    for s in cfg.get("skills", []):
        if s.get("category_id"):
            mins_cat[s["category_id"]] += mins_skill.get(s["id"], 0)

    sub_m, sub_xp = _mastery_entries("subject", cfg.get("subjects", []), mins_sub)
    sk_m, sk_xp = _mastery_entries("skill", cfg.get("skills", []), mins_skill)
    cat_m, cat_xp = _mastery_entries("category", cfg.get("skill_categories", []), mins_cat, allow_archived=False)
    return sub_m + sk_m + cat_m, sub_xp + sk_xp + cat_xp


def _week_records(records, week):
    return [r for r in records if _week_key(r.get("date", "")) == week]


def compute_quest_progress(d):
    """Evaluate weekly quests across all ISO weeks; return (this_week_status, total_xp)."""
    all_weeks = {
        _week_key(r.get("date", ""))
        for coll in ("self_study", "attendance")
        for r in d.get(coll, [])
    } - {None}
    this_week = _week_key(_today_str())
    all_weeks.add(this_week)

    total_xp, this_week_status = 0, []
    for week in all_weeks:
        done_study = [r for r in _week_records(d.get("self_study", []), week) if r.get("status") == "Done"]
        att = _week_records(d.get("attendance", []), week)
        results = {
            "days3": len({r.get("date") for r in done_study}) >= QUEST_DAYS3_MIN_DAYS,
            "hours5": sum(r.get("minutes", 0) for r in done_study) / 60.0 >= QUEST_HOURS5_MIN_HOURS,
            "variety2": len({(r.get("subject_id"), r.get("skill_id")) for r in done_study if r.get("subject_id") or r.get("skill_id")}) >= QUEST_VARIETY2_MIN_ITEMS,
            "attendance3": len(att) >= QUEST_ATTENDANCE3_MIN_LOGGED,
        }
        total_xp += sum(q["xp"] for q in QUEST_DEFS if results.get(q["id"]))
        if week == this_week:
            this_week_status = [{"id": q["id"], "label": q["label"], "xp": q["xp"], "done": results.get(q["id"], False)} for q in QUEST_DEFS]
    return this_week_status, total_xp


def compute_login_xp(d):
    """Compute cumulative login XP including streak-milestone bonuses."""
    dates = sorted(set(d.get("logins", [])))
    if not dates:
        return 0
    try:
        objs = [datetime.strptime(x, "%Y-%m-%d").date() for x in dates]
    except Exception:
        return 0
    xp, run = 0, 1
    for i, obj in enumerate(objs):
        run = run + 1 if i > 0 and (obj - objs[i - 1]).days == 1 else 1
        xp += LOGIN_XP_STREAK_BONUS if run % LOGIN_XP_STREAK_BONUS_EVERY == 0 else LOGIN_XP_DAILY
    return xp


def _login_stats(d):
    login_dates = sorted(set(d.get("logins", [])))
    this_week = _week_key(_today_str())
    streak_current, streak_best = compute_streak(d)
    return {
        "login_dates": login_dates,
        "login_days_total": len(login_dates),
        "login_days_this_week": sum(1 for day in login_dates if _week_key(day) == this_week),
        "login_streak_current": streak_current,
        "login_streak_best": streak_best,
    }


def title_for_level(level):
    """Return the highest unlocked RPG title for level."""
    title = TITLE_TIERS[0][1]
    for lvl, name in TITLE_TIERS:
        if level >= lvl:
            title = name
        else:
            break
    return title
