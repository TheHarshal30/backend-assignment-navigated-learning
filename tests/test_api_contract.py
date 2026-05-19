"""Smoke tests asserting the response shapes from the assignment PDF.

These intentionally check field *names*, not just status codes, so future
refactors can't silently break the documented contract.
"""
from tests.conftest import add_activity, set_proficiency


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_map_contract(client, topics, users, token_for):
    set_proficiency(users["learner1"], topics["T1"], 0.7)
    set_proficiency(users["learner1"], topics["T2"], 0.4)
    token = token_for(users["learner1"])

    body = client.get(
        f"/learner/{users['learner1'].id}/map", headers=_auth(token)
    ).get_json()

    assert set(body.keys()) >= {"learner_id", "topics", "edges"}
    for t in body["topics"]:
        assert set(t.keys()) >= {"id", "name", "proficiency"}
    for e in body["edges"]:
        assert set(e.keys()) == {"from", "to"}


def test_activities_contract(client, topics, users, token_for):
    add_activity(users["learner1"], topics["T1"], "reading")
    add_activity(users["learner1"], topics["T1"], "coding")
    token = token_for(users["learner1"])

    body = client.get(
        f"/learner/{users['learner1'].id}/activities", headers=_auth(token)
    ).get_json()

    # PDF sample uses `activities` as the key.
    assert "activities" in body
    assert body["activities"]["reading"] == 1
    assert body["activities"]["coding"] == 1
    # All four canonical activity types are always present (0 if unused).
    assert set(body["activities"].keys()) == {"reading", "coding", "discussion", "quiz"}


def test_recommendations_contract(client, topics, users, token_for):
    set_proficiency(users["learner1"], topics["T1"], 0.9)
    set_proficiency(users["learner1"], topics["T2"], 0.4)
    token = token_for(users["learner1"])

    body = client.get(
        f"/learner/{users['learner1'].id}/recommendations", headers=_auth(token)
    ).get_json()

    assert "recommendations" in body
    assert len(body["recommendations"]) > 0
    for rec in body["recommendations"]:
        # PDF sample requires `topic` and `reason`. We additionally expose
        # `topic_id` (stable external id) and `category`.
        assert "topic" in rec
        assert "reason" in rec
        assert isinstance(rec["topic"], str)
        assert isinstance(rec["reason"], str)


def test_empty_data_returns_empty_not_null(client, topics, users, token_for):
    token = token_for(users["learner1"])

    activities = client.get(
        f"/learner/{users['learner1'].id}/activities", headers=_auth(token)
    ).get_json()
    assert activities["activities"] == {"reading": 0, "coding": 0, "discussion": 0, "quiz": 0}

    recs = client.get(
        f"/learner/{users['learner1'].id}/recommendations", headers=_auth(token)
    ).get_json()
    assert isinstance(recs["recommendations"], list)
