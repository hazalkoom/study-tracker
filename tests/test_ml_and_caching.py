"""Tests for pure-NumPy ML predictions (replacing scikit-learn) and tree caching."""
import time

import industrial_core as ic
import server


def test_fit_score_model_exact_linear_fit():
    X = [
        [60.0, 4.0, 0.5],
        [120.0, 6.0, 0.8],
        [180.0, 5.0, 1.0],
        [240.0, 8.0, 0.9],
        [90.0, 7.0, 0.6],
    ]
    # y = 2 + 0.05*mins - 0.3*diff + 4*att_rate
    y = [2.0 + 0.05 * r[0] - 0.3 * r[1] + 4.0 * r[2] for r in X]

    model = server._fit_score_model(X, y)
    assert model is not None
    preds = model.predict([[150.0, 5.0, 0.8]])
    expected = 2.0 + 0.05 * 150.0 - 0.3 * 5.0 + 4.0 * 0.8
    assert abs(float(preds[0]) - expected) < 1e-5


def test_fit_score_model_cold_start_returns_none():
    assert server._fit_score_model([[60.0, 5.0, 0.8]], [12.0]) is None


def test_urgency_recommendations_with_and_without_ml():
    cfg = {
        "subjects": [
            {"id": "s1", "name": "Math", "difficulty": 8},
            {"id": "s2", "name": "Physics", "difficulty": 7},
        ]
    }
    d = {
        "self_study": [
            {"subject_id": "s1", "date": "2026-10-01", "minutes": 60, "difficulty": 8},
            {"subject_id": "s2", "date": "2026-10-05", "minutes": 300, "difficulty": 7},
        ],
        "attendance": [],
        "exams": [
            {"subject_id": "s1", "date": "2026-10-10", "status": "done", "score": 8.0},
            {"subject_id": "s2", "date": "2026-10-15", "status": "done", "score": 16.0},
            {"subject_id": "s1", "date": "2026-10-20", "status": "done", "score": 9.0},
            {"subject_id": "s2", "date": "2026-10-25", "status": "done", "score": 17.0},
            {"subject_id": "s1", "name": "Final", "date": "2099-01-10", "status": "scheduled"},
        ],
    }

    recs_ml = server.get_urgency_recommendations(cfg, d, ml_enabled=True)
    assert isinstance(recs_ml, list) and len(recs_ml) >= 1
    assert any(r.get("source") == "ml_predictive" for r in recs_ml)

    recs_heuristic = server.get_urgency_recommendations(cfg, d, ml_enabled=False)
    assert isinstance(recs_heuristic, list)
    assert all(r.get("source") != "ml_predictive" for r in recs_heuristic)


def test_pattern_insights_without_sklearn():
    cfg = {
        "subjects": [
            {"id": "s1", "name": "Math", "difficulty": 8},
            {"id": "s2", "name": "Physics", "difficulty": 8},
            {"id": "s3", "name": "History", "difficulty": 3},
        ]
    }
    d = {
        "self_study": [
            {"subject_id": "s1", "date": "2026-10-01", "minutes": 120, "difficulty": 8},
            {"subject_id": "s2", "date": "2026-10-02", "minutes": 130, "difficulty": 8},
            {"subject_id": "s3", "date": "2026-10-03", "minutes": 40, "difficulty": 3},
        ],
        "attendance": [],
        "exams": [
            {"subject_id": "s1", "date": "2026-10-10", "status": "done", "score": 10.0},
            {"subject_id": "s2", "date": "2026-10-12", "status": "done", "score": 16.0},
            {"subject_id": "s3", "date": "2026-10-14", "status": "done", "score": 18.0},
        ],
    }
    insights = server.get_pattern_insights(cfg, d)
    assert isinstance(insights, list)


def test_load_tree_uses_mtime_cache():
    first = ic.load_tree()
    t0 = time.perf_counter()
    second = ic.load_tree()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert first is second
    assert elapsed_ms < 5.0


def test_pearson_correlation_and_spaced_repetition():
    assert server.pearson_correlation([1, 2, 3], [2, 4, 6]) == 1.0
    assert server.pearson_correlation([1], [1]) is None
    assert server.pearson_correlation([1, 1, 1], [2, 3, 4]) is None

    cfg = {
        "subjects": [{"id": "s1", "name": "Biology", "difficulty": 9}],
        "skills": [],
    }
    d = {
        "self_study": [{"subject_id": "s1", "date": "2020-01-01", "status": "Done", "minutes": 30}],
        "attendance": [],
        "exams": [],
    }
    sr = server.get_spaced_repetition_recs(cfg, d)
    assert len(sr) == 1
    assert sr[0]["source"] == "spaced_repetition"


def test_get_recommendations_combined_pipeline():
    cfg = {
        "ml_prediction_enabled": True,
        "subjects": [
            {"id": "s1", "name": "Math", "difficulty": 8},
            {"id": "s2", "name": "Art", "difficulty": 3, "archived": True},
        ],
        "skills": [],
    }
    d = {
        "self_study": [],
        "attendance": [{"subject_id": "s1", "status": "absent"}],
        "exams": [],
    }
    recs = server.get_recommendations(cfg, d)
    assert any("Attendance for Math" in r["msg"] for r in recs)
    assert any("haven't logged any focus time for Math" in r["msg"] for r in recs)
    assert all("Art" not in r["msg"] for r in recs)
