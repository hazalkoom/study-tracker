"""Unit tests for cultivar.services.rpg (streaks, badges, mastery, quests, logins, titles)."""
from cultivar.services import rpg


def test_streak_and_login_xp():
    d = {
        "self_study": [
            {"date": "2026-10-01", "status": "Done", "minutes": 30},
            {"date": "2026-10-02", "status": "Done", "minutes": 30},
            {"date": "2026-10-03", "status": "Done", "minutes": 30},
        ],
        "logins": ["2026-10-01", "2026-10-02", "2026-10-03"],
    }
    cur, best = rpg.compute_streak(d)
    assert best == 3
    assert cur == 0
    assert rpg.compute_login_xp(d) > 0


def test_badges_mastery_quests_and_titles():
    cfg = {
        "subjects": [{"id": "s1", "name": "Math"}],
        "skills": [{"id": "k1", "name": "Python", "category_id": "c1"}],
        "skill_categories": [{"id": "c1", "name": "CS"}],
    }
    d = {
        "self_study": [
            {"subject_id": "s1", "date": "2026-12-01", "status": "Done", "minutes": 180, "created": "2026-12-01T07:00:00"},
            {"skill_id": "k1", "date": "2026-12-02", "status": "Done", "minutes": 180, "created": "2026-12-02T23:00:00"},
            {"subject_id": "s1", "date": "2026-12-03", "status": "Done", "minutes": 120, "created": "2026-12-03T14:00:00"},
        ],
        "attendance": [
            {"subject_id": "s1", "date": "2026-12-01", "status": "present"},
            {"subject_id": "s1", "date": "2026-12-02", "status": "present"},
            {"subject_id": "s1", "date": "2026-12-03", "status": "present"},
        ],
        "exams": [{"subject_id": "s1", "score": 19.0}],
        "logins": ["2026-12-01", "2026-12-02"],
        "activity_log": [{"kind": "page", "page": "dashboard", "minutes": 10}],
    }
    badges, badge_xp = rpg.compute_badge_progress(d)
    assert len(badges) > 0 and badge_xp >= 0

    mastery, mastery_xp = rpg.compute_mastery(cfg, d)
    assert len(mastery) == 3 and mastery_xp >= 0

    this_week, quest_xp = rpg.compute_quest_progress(d)
    assert len(this_week) > 0 and quest_xp > 0

    assert isinstance(rpg.title_for_level(1), str)
    assert isinstance(rpg.title_for_level(999), str)
