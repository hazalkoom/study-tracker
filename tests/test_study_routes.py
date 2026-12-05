"""Contract tests for study, timetable, filetree, botanarium, stats, and export routes."""
import io
import zipfile


def test_academic_year_subject_and_skill_lifecycle(seeded_profile):
    client, name = seeded_profile

    yr = client.post(
        f"/api/{name}/years",
        json={"label": "2026-2027", "start_date": "2026-09-01", "end_date": "2027-06-30"},
    )
    assert yr.status_code == 200
    year_id = yr.get_json()["year"]["id"]

    sub = client.post(
        f"/api/{name}/subjects",
        json={"name": "Algorithms", "difficulty": 7, "year_id": year_id},
    )
    assert sub.status_code == 200
    sub_id = sub.get_json()["subject"]["id"]

    upd = client.put(f"/api/{name}/subjects/{sub_id}", json={"difficulty": 8})
    assert upd.status_code == 200

    sk = client.post(f"/api/{name}/skills", json={"name": "Python", "difficulty": 5})
    assert sk.status_code == 200
    assert sk.get_json()["ok"] is True


def test_self_study_attendance_exams_and_events(seeded_profile):
    client, name = seeded_profile
    sub_id = client.post(f"/api/{name}/subjects", json={"name": "Math"}).get_json()["subject"]["id"]

    ss = client.post(
        f"/api/{name}/self_study",
        json={"subject_id": sub_id, "date": "2026-12-01", "time": "14:00", "minutes": 60, "difficulty": 6},
    )
    assert ss.status_code == 200
    ss_json = ss.get_json()
    assert ss_json["xp_earned"] > 0
    rec_id = ss_json["record"]["id"]

    assert client.put(f"/api/{name}/self_study/{rec_id}", json={"minutes": 90}).status_code == 200
    assert client.delete(f"/api/{name}/self_study/{rec_id}").status_code == 200

    att = client.post(
        f"/api/{name}/attendance",
        json={"subject_id": sub_id, "date": "2026-12-01", "type": "C", "status": "present", "minutes": 90},
    )
    assert att.status_code == 200

    ex = client.post(
        f"/api/{name}/exams",
        json={"subject_id": sub_id, "name": "Midterm", "date": "2026-12-10", "score": 17.5},
    )
    assert ex.status_code == 200
    assert ex.get_json()["exam"]["score"] == 17.5

    ev = client.post(
        f"/api/{name}/events",
        json={"name": "Study Group", "date": "2026-12-05", "minutes": 45},
    )
    assert ev.status_code == 200


def test_filetree_crud_and_traversal_rejection(seeded_profile):
    client, name = seeded_profile
    sub_id = client.post(f"/api/{name}/subjects", json={"name": "Physics"}).get_json()["subject"]["id"]
    base = f"/api/{name}/filetree/subject/{sub_id}"

    assert client.get(base).status_code == 200
    assert client.post(f"{base}/mkdir", json={"path": "", "name": "notes"}).status_code == 200
    assert client.post(f"{base}/newfile", json={"path": "notes", "name": "ch1.md", "content": "# Ch1"}).status_code == 200

    read_res = client.get(f"{base}/read_text", query_string={"path": "notes/ch1.md"})
    assert read_res.status_code == 200
    assert read_res.get_json()["content"] == "# Ch1"

    assert client.put(f"{base}/write_text", json={"path": "notes/ch1.md", "content": "# Updated"}).status_code == 200
    assert client.put(f"{base}/meta", json={"path": "notes/ch1.md", "notes": "important"}).status_code == 200
    meta_res = client.get(f"{base}/meta", query_string={"path": "notes/ch1.md"})
    assert meta_res.status_code == 200
    assert meta_res.get_json()["notes"] == "important"

    dl_res = client.get(f"{base}/download", query_string={"path": "notes/ch1.md"})
    assert dl_res.status_code == 200
    assert dl_res.data == b"# Updated"

    # Path traversal must be rejected
    bad_res = client.get(f"{base}/read_text", query_string={"path": "../escape.txt"})
    assert bad_res.status_code in (400, 404)

    assert client.post(f"{base}/delete", json={"path": "notes/ch1.md"}).status_code == 200


def test_botanarium_stats_and_export(seeded_profile):
    client, name = seeded_profile

    cat = client.get(f"/api/{name}/botanarium/catalog")
    assert cat.status_code == 200
    assert isinstance(cat.get_json(), (dict, list))

    bank = client.get(f"/api/{name}/botanarium/bank")
    assert bank.status_code == 200

    stats = client.get(f"/api/{name}/stats")
    assert stats.status_code == 200
    assert isinstance(stats.get_json(), dict)

    exp = client.get(f"/api/{name}/export")
    assert exp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exp.data)) as zf:
        names = zf.namelist()
        assert any(n.endswith("config.json") for n in names)
        assert any(n.endswith("data.json") for n in names)
