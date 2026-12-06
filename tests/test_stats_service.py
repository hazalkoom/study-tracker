"""Contract tests for cultivar.services.stats and /api/<name>/stats."""


def test_stats_payload_aggregates_study_attendance_and_exams(seeded_profile):
    client, name = seeded_profile
    sub_id = client.post(
        f"/api/{name}/subjects", json={"name": "Calculus", "difficulty": 7}
    ).get_json()["subject"]["id"]

    client.post(
        f"/api/{name}/self_study",
        json={"subject_id": sub_id, "date": "2026-11-10", "minutes": 90, "difficulty": 7, "status": "Done"},
    )
    client.post(
        f"/api/{name}/attendance",
        json={"subject_id": sub_id, "date": "2026-11-10", "type": "C", "status": "present", "minutes": 60},
    )
    client.post(
        f"/api/{name}/exams",
        json={"subject_id": sub_id, "name": "Quiz 1", "date": "2026-11-10", "status": "done", "score": 16.0},
    )

    res = client.get(f"/api/{name}/stats")
    assert res.status_code == 200
    body = res.get_json()

    assert body["self_study"]["total_minutes"] == 90
    assert body["self_study"]["by_subject"]["Calculus"] == 90
    assert body["attendance"]["present"] == 1
    assert body["exams"]["total"] == 1
    assert body["exams"]["done"] == 1
    assert body["exam_scores"]["avg_score"] == 16.0
    assert body["attendance_score_impact"]["Calculus"]["avg_score_when_present"] == 16.0
    assert body["time_allocation"]["self_study"] == 90
    assert body["time_allocation"]["attendance"] == 60
    assert len(body["xp_over_time"]) >= 1
