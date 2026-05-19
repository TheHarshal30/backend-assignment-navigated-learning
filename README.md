# Gooru Learning Navigator — Backend

A Flask + MySQL backend that models a learner's mastery of a topic graph, the
activities they perform, and recommends what they should learn next. Two roles
exist: **learners** (who can see their own data) and **teachers** (who can see
any learner's data and update proficiencies).

The shape of the API is designed to be directly consumable by a D3-style force
graph or other visualisation on the frontend — `topics` and `edges` come back
as flat arrays.

---

## 1. Mental model

```
       T1 (Linear Algebra)
              │
              ▼
       T2 (Probability)
              │
              ▼
       T3 (Neural Networks)
```

- A **topic** is a unit of knowledge. Topics carry stable external IDs (`T1`,
  `T2`, …) so the API never leaks internal database keys.
- A **prerequisite** edge says "to learn X, you should know Y first".
- A learner's **proficiency** on a topic is a number in `[0, 1]`. A topic is
  considered *mastered* once proficiency ≥ `PROFICIENCY_THRESHOLD` (default
  `0.7`).
- An **activity log** records every interaction (`reading`, `coding`,
  `discussion`, `quiz`). Aggregated counts feed a **diversity** signal.
- A **recommendation** is a topic the learner should tackle next, accompanied
  by a human-readable reason.

---

## 2. Database schema

| Table | Purpose |
|-------|---------|
| `users` | accounts + role (`learner` / `teacher`), PBKDF2-hashed passwords |
| `topics` | one row per topic; `external_id` is the public identifier |
| `prerequisites` | directed edges (`topic_id` depends on `prereq_topic_id`) |
| `learning_paths` / `learning_path_nodes` | named pedagogical sequences with ordered topics |
| `learner_proficiency` | per-learner, per-topic mastery in `[0, 1]` |
| `activity_logs` | append-only log of learner activities |

Design notes:

- `external_id` on `topics` lets the API expose stable, human-readable IDs
  (`T1`) while keeping integer PKs internally.
- `learner_proficiency` is the natural normalized form for a many-to-many
  with attributes — one row per (learner, topic) pair. Updates happen either
  through the teacher endpoint or (in a real system) a background process
  that watches `activity_logs`.
- `activity_logs.topic_id` is `ON DELETE SET NULL` so deleting a topic
  doesn't destroy historical engagement data.
- Schema lives in `migrations/versions/0001_initial.py`. Run `flask db
  upgrade` to apply.

---

## 3. Project layout

```
backend-assignment/
├── app/
│   ├── __init__.py           # app factory, blueprints, error & JWT handlers
│   ├── extensions.py         # db, migrate, jwt singletons
│   ├── models.py             # SQLAlchemy models
│   ├── auth/                 # /auth/login + role decorators
│   ├── learner/              # /learner/<id>/{map,activities,recommendations}
│   ├── teacher/              # /teacher/learners, /teacher/proficiency
│   ├── activities/           # /activities/log
│   └── utils/                # prerequisites, recommendations, diversity logic
├── migrations/               # Flask-Migrate / Alembic
├── seed.py                   # mock data for development
├── wsgi.py                   # app entry point
├── config.py                 # env-driven configuration
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── entrypoint.sh             # waits for DB, runs migrations + seed, starts Flask
```

Business logic is intentionally kept out of route handlers — the route file is
thin, and `app/utils/*.py` contains the actual heuristics.

---

## 4. Run it

### Option A — Docker (recommended)

```bash
docker compose up --build
```

That brings up MySQL 8, waits for it to be healthy, runs the migration, seeds
mock data, and starts Flask on `http://localhost:5000`.

### Option B — local Python

Prereqs: Python 3.9+, a running MySQL 8 with a `gooru` database.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # edit DATABASE_URL / JWT_SECRET_KEY
export $(grep -v '^#' .env | xargs)
flask db upgrade
python seed.py
flask run
```

Health check:

```bash
curl http://localhost:5000/health
# {"status":"ok"}
```

---

## 5. Seed accounts

| Email | Password | Role |
|-------|----------|------|
| `teacher@example.com` | `teacher123` | teacher |
| `learner1@example.com` | `learner123` | learner |
| `learner2@example.com` | `learner123` | learner |

`learner1` has proficiency `{T1: 0.70, T2: 0.40}` and a mix of activity types.
`learner2` has `{T1: 0.20}` and only `reading` activities (low diversity).

---

## 6. API

All endpoints return JSON. Protected endpoints require an `Authorization:
Bearer <token>` header.

| Method | Path | Roles | Description |
|--------|------|-------|-------------|
| `POST` | `/auth/login` | public | exchange email/password for a JWT |
| `GET`  | `/learner/<id>/map` | self-learner or teacher | topic graph + the learner's proficiencies |
| `GET`  | `/learner/<id>/activities` | self-learner or teacher | activity counts + diversity flag |
| `GET`  | `/learner/<id>/recommendations` | self-learner or teacher | next-best topics with reasons |
| `POST` | `/activities/log` | any logged-in user | record one activity |
| `GET`  | `/teacher/learners` | teacher | list of all learners |
| `PUT`  | `/teacher/proficiency` | teacher | set a learner's proficiency on a topic |
| `GET`  | `/health` | public | liveness probe |

### 6.1 Login

```bash
curl -s -X POST http://localhost:5000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"learner1@example.com","password":"learner123"}'
```

```json
{
  "access_token": "eyJhbGciOi...",
  "user": {"id": 2, "email": "learner1@example.com", "role": "learner", "name": "Lana Learner"}
}
```

### 6.2 Learner map

```bash
TOKEN=...  # from /auth/login
curl -s http://localhost:5000/learner/2/map -H "Authorization: Bearer $TOKEN"
```

```json
{
  "learner_id": 2,
  "topics": [
    {"id": "T1", "name": "Linear Algebra",   "proficiency": 0.70},
    {"id": "T2", "name": "Probability",      "proficiency": 0.40},
    {"id": "T3", "name": "Neural Networks",  "proficiency": 0.00}
  ],
  "edges": [
    {"from": "T1", "to": "T2"},
    {"from": "T2", "to": "T3"}
  ]
}
```

### 6.3 Activities

```json
{
  "learner_id": 2,
  "activities": {"reading": 3, "coding": 1, "discussion": 1, "quiz": 1},
  "diversity": {
    "total": 6,
    "low_diversity": false,
    "dominant_activity": "reading",
    "dominant_share": 0.5
  }
}
```

`activities` matches the assignment sample contract. `diversity` is an
additive insight block — clients that only care about counts can ignore it.

### 6.4 Recommendations

```json
{
  "learner_id": 2,
  "recommendations": [
    {
      "topic": "Probability",
      "topic_id": "T2",
      "reason": "All prerequisites met; current proficiency 0.40 is below mastery threshold 0.70.",
      "category": "ready"
    },
    {
      "topic": "Neural Networks",
      "topic_id": "T3",
      "reason": "Missing prerequisite(s): Probability (0.40/0.70).",
      "category": "fallback"
    }
  ]
}
```

`category` values:
- `ready` — prerequisites met, learner can attempt this topic.
- `strengthen_prereq` — gated by a prerequisite that's partially learned
  (0.3 ≤ proficiency < threshold); the prerequisite itself is what gets
  surfaced.
- `fallback` — gated by a prerequisite the learner hasn't started yet.

### 6.5 Log an activity

```bash
curl -s -X POST http://localhost:5000/activities/log \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"activity_type":"quiz","topic_id":"T2"}'
```

Learners log against themselves automatically. Teachers must include
`"learner_id": <id>` to attribute the activity.

### 6.6 Teacher updates proficiency

```bash
curl -s -X PUT http://localhost:5000/teacher/proficiency \
  -H "Authorization: Bearer $TEACHER_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"learner_id":2,"topic_id":"T2","proficiency":0.75}'
```

### 6.7 Status codes

| Code | When |
|------|------|
| `200` | success |
| `201` | resource created (activity log) |
| `400` | malformed body / bad value |
| `401` | missing, invalid, or expired token |
| `403` | authenticated but not permitted (learner accessing another learner) |
| `404` | learner / topic not found |

---

## 7. Learning logic

### 7.1 Prerequisites

`app/utils/prerequisites.py` exposes `prerequisite_status(topic, profs)` which
returns one row per direct prerequisite with the learner's current proficiency
and whether it clears the threshold.

### 7.2 Recommendations

`app/utils/recommendations.py` walks every non-mastered topic and bins it:

1. **ready** — all prerequisites cleared.
2. **strengthen_prereq** — at least one prerequisite is partially learned
   (`0.3 ≤ proficiency < threshold`); surface that prerequisite to push it
   over the line.
3. **fallback** — gated by a prerequisite the learner hasn't started; surface
   the gated topic with its missing prerequisites listed in the reason.

Ready topics are ranked first, then strengthen items, then fallback items
ordered by lowest proficiency. The combined list is deduped globally so a
topic that fits multiple categories (e.g. both directly recommendable *and* a
partial prerequisite for another topic) appears once, under its strongest
category.

### 7.3 Diversity

`app/utils/diversity.py` groups `activity_logs` by `activity_type`. If the
most common type accounts for more than `DIVERSITY_DOMINANCE_THRESHOLD` (default
70%) of all activities, the response flags `low_diversity: true`.

---

## 8. Security

- Passwords hashed with `werkzeug.security.generate_password_hash` (PBKDF2).
- JWTs signed with `JWT_SECRET_KEY` (env var; **must** be overridden in
  production).
- **Role is fetched from the database on every protected request**, not read
  from the JWT — a tampered token can't escalate a learner into a teacher.
- A learner accessing another learner's URL gets `403`, not `404`, so the
  client can distinguish auth failures from missing resources.
- The API never leaks integer PKs for topics; clients use external IDs.

---

## 9. Environment variables

| Name | Default | Notes |
|------|---------|-------|
| `DATABASE_URL` | `mysql+pymysql://gooru:gooru@localhost:3306/gooru` | SQLAlchemy URL |
| `JWT_SECRET_KEY` | `change-me-in-prod` | **set in production** |
| `PROFICIENCY_THRESHOLD` | `0.7` | mastery cutoff used by recommendations |
| `DIVERSITY_DOMINANCE_THRESHOLD` | `0.7` | low-diversity cutoff |
| `FLASK_APP` | `wsgi.py` | for the Flask CLI |

---

## 10. Assumptions

- Proficiency is updated either by the teacher endpoint or by an external
  process; the current implementation does not infer proficiency from activity
  logs.
- Activity logs are append-only; there is no delete endpoint.
- One JWT identity per session; refresh tokens are out of scope.
- `learner_id` in URLs is the integer DB ID. External topic IDs (`T1`) are
  used in payloads.
- Tests live in [tests/](tests/) and run against in-memory SQLite (see
  §11 below).

---

## 11. Tests

Pytest covers the recommendation engine, diversity logic, and role decorator
end-to-end through the Flask test client. Tests run against an in-memory
SQLite database — no MySQL or Docker needed.

```bash
pip install -r requirements.txt
pytest
```

26 tests covering:

- **Recommendations** ([tests/test_recommendations.py](tests/test_recommendations.py)) — `ready` / `strengthen_prereq` / `fallback` classification, mastered topics omitted, no duplicate topics, reasons populated.
- **Diversity** ([tests/test_diversity.py](tests/test_diversity.py)) — empty history, single-type dominance, balanced history, threshold boundary.
- **Role access** ([tests/test_role_access.py](tests/test_role_access.py)) — missing/invalid tokens return `401`, learners can't access other learners (`403`), teachers can access any learner, teacher-only endpoints reject learners, role resolves from DB (a deleted user's token stops working immediately).
- **API contract** ([tests/test_api_contract.py](tests/test_api_contract.py)) — response field names match the PDF samples (`topics`/`edges`/`activities`/`recommendations[].topic`), all four activity types always present, empty data returns zeros and arrays (not `null`).

---

## 12. Assignment requirements mapping

Cross-reference of the assignment brief against this codebase.

| Requirement | Where |
|---|---|
| **Part 1** — learner profiles, proficiency, paths, activity logs, FKs, migration files | [migrations/versions/0001_initial.py](migrations/versions/0001_initial.py), [app/models.py](app/models.py) |
| **Part 2** — `/learner/<id>/map`, `/activities`, `/recommendations` with PDF-matching JSON | [app/learner/routes.py](app/learner/routes.py); contract enforced by [tests/test_api_contract.py](tests/test_api_contract.py) |
| **Part 3** — incomplete prerequisites, recommendation heuristics, diversity, ≥70% threshold, no logic hidden in SQL | [app/utils/prerequisites.py](app/utils/prerequisites.py), [app/utils/recommendations.py](app/utils/recommendations.py), [app/utils/diversity.py](app/utils/diversity.py) |
| **Part 4** — learner sees own data only, teacher sees all, JWT auth, RBAC, no sensitive data leaked | [app/auth/decorators.py](app/auth/decorators.py), [app/auth/routes.py](app/auth/routes.py); covered by [tests/test_role_access.py](tests/test_role_access.py) |
| **Part 5** — flat JSON for D3, external IDs not raw PKs, empty-data handling, blueprints, env vars, Docker, run scripts, local setup docs | blueprints in [app/](app/), [Dockerfile](Dockerfile) + [docker-compose.yml](docker-compose.yml), [entrypoint.sh](entrypoint.sh), §4 above |
| **Deliverables** — README sections, migration files, API testing examples | this file (§1–§11), `migrations/`, curl examples in §6 |
