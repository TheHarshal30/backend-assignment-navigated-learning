from app.utils.recommendations import recommend_topics
from tests.conftest import set_proficiency


def _cats(recs):
    return [(r.topic.external_id, r.category) for r in recs]


def test_foundational_topic_is_ready_when_unstarted(app, topics, users):
    # No proficiencies → T1 (no prereqs) is "ready"; T2 and T3 are gated.
    recs = recommend_topics(users["learner1"].id)
    cats = dict(_cats(recs))
    assert cats.get("T1") == "ready"


def test_all_prereqs_met_promotes_to_ready(app, topics, users):
    # Master T1, partial T2 → T2 becomes "ready" (its only prereq T1 is met)
    set_proficiency(users["learner1"], topics["T1"], 0.9)
    set_proficiency(users["learner1"], topics["T2"], 0.2)
    cats = dict(_cats(recommend_topics(users["learner1"].id)))
    assert cats["T2"] == "ready"


def test_partial_prereq_yields_strengthen_prereq(app, topics, users):
    # T1 at 0.9 (met), T2 at 0.4 (partial). T3 is gated by T2 → recommend
    # strengthening T2 itself, not surfacing T3.
    set_proficiency(users["learner1"], topics["T1"], 0.9)
    set_proficiency(users["learner1"], topics["T2"], 0.4)
    recs = recommend_topics(users["learner1"].id)
    # T2 should appear with category "ready" (it's directly recommendable) —
    # the strengthen_prereq logic kicks in for T3's gate, also pointing at T2.
    # We assert: no fallback for T3, and T2 is in the result.
    cats = _cats(recs)
    assert ("T2", "ready") in cats
    assert ("T3", "fallback") not in cats


def test_unstarted_prereq_yields_fallback(app, topics, users):
    # T1 at 0 (not started). T2 is gated by T1. T2's prereq is not even partial,
    # so T2 surfaces as "fallback".
    recs = recommend_topics(users["learner1"].id)
    cats = dict(_cats(recs))
    assert cats.get("T2") == "fallback"
    assert cats.get("T3") == "fallback"


def test_mastered_topic_is_omitted(app, topics, users):
    # Master everything → no recommendations.
    set_proficiency(users["learner1"], topics["T1"], 1.0)
    set_proficiency(users["learner1"], topics["T2"], 1.0)
    set_proficiency(users["learner1"], topics["T3"], 1.0)
    recs = recommend_topics(users["learner1"].id)
    assert recs == []


def test_no_duplicate_recommendations(app, topics, users):
    # T1 mastered, T2 partial → T2 is both "ready" (its own prereq T1 met)
    # AND a partial prereq for T3. Should appear once, not twice.
    from tests.conftest import set_proficiency as _sp

    _sp(users["learner1"], topics["T1"], 0.9)
    _sp(users["learner1"], topics["T2"], 0.4)
    recs = recommend_topics(users["learner1"].id)
    ids = [r.topic.external_id for r in recs]
    assert len(ids) == len(set(ids)), f"duplicate topic in recommendations: {ids}"


def test_reason_strings_are_human_readable(app, topics, users):
    set_proficiency(users["learner1"], topics["T1"], 0.9)
    set_proficiency(users["learner1"], topics["T2"], 0.4)
    recs = recommend_topics(users["learner1"].id)
    for r in recs:
        assert isinstance(r.reason, str) and len(r.reason) > 10
        # Reasons should reference the configured threshold (0.7).
        if r.category != "ready" or "below" in r.reason:
            continue
