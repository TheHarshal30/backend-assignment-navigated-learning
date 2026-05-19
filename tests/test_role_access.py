def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_missing_token_returns_401(client, topics, users):
    r = client.get(f"/learner/{users['learner1'].id}/map")
    assert r.status_code == 401


def test_invalid_token_returns_401(client, topics, users):
    r = client.get(
        f"/learner/{users['learner1'].id}/map",
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert r.status_code == 401


def test_learner_can_access_own_map(client, topics, users, token_for):
    token = token_for(users["learner1"])
    r = client.get(f"/learner/{users['learner1'].id}/map", headers=_auth(token))
    assert r.status_code == 200
    body = r.get_json()
    assert body["learner_id"] == users["learner1"].id
    assert {t["id"] for t in body["topics"]} == {"T1", "T2", "T3"}
    assert {(e["from"], e["to"]) for e in body["edges"]} == {("T1", "T2"), ("T2", "T3")}


def test_learner_cannot_access_other_learner(client, topics, users, token_for):
    token = token_for(users["learner1"])
    r = client.get(f"/learner/{users['learner2'].id}/map", headers=_auth(token))
    assert r.status_code == 403


def test_teacher_can_access_any_learner(client, topics, users, token_for):
    token = token_for(users["teacher"])
    r = client.get(f"/learner/{users['learner2'].id}/map", headers=_auth(token))
    assert r.status_code == 200


def test_learner_blocked_from_teacher_endpoint(client, users, token_for):
    token = token_for(users["learner1"])
    r = client.get("/teacher/learners", headers=_auth(token))
    assert r.status_code == 403


def test_teacher_lists_learners(client, users, token_for):
    token = token_for(users["teacher"])
    r = client.get("/teacher/learners", headers=_auth(token))
    assert r.status_code == 200
    emails = {u["email"] for u in r.get_json()["learners"]}
    assert emails == {"l1@x.com", "l2@x.com"}


def test_missing_learner_returns_404(client, topics, users, token_for):
    token = token_for(users["teacher"])
    r = client.get("/learner/9999/map", headers=_auth(token))
    assert r.status_code == 404


def test_login_returns_token(client, users):
    r = client.post(
        "/auth/login",
        json={"email": "l1@x.com", "password": "pw"},
    )
    assert r.status_code == 200
    body = r.get_json()
    assert "access_token" in body
    assert body["user"]["role"] == "learner"


def test_login_bad_password_returns_401(client, users):
    r = client.post("/auth/login", json={"email": "l1@x.com", "password": "wrong"})
    assert r.status_code == 401


def test_role_is_resolved_from_db_not_token(client, app, users, token_for):
    """A learner's token must not grant teacher access even if reused after a
    DB role change for someone else. We assert the live DB lookup by deleting
    the user and confirming the token no longer authenticates."""
    from app.extensions import db as _db

    token = token_for(users["learner1"])
    _db.session.delete(users["learner1"])
    _db.session.commit()
    r = client.get("/teacher/learners", headers=_auth(token))
    # User no longer exists → unauthorized, not silently authorized off the token.
    assert r.status_code == 401
