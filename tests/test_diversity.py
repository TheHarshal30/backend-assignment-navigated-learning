from app.utils.diversity import activity_counts, diversity_summary
from tests.conftest import add_activity


def test_empty_history_is_not_low_diversity(app, users):
    counts = activity_counts(users["learner1"].id)
    summary = diversity_summary(counts)
    assert summary["total"] == 0
    assert summary["low_diversity"] is False
    assert summary["dominant_activity"] is None


def test_single_activity_type_is_low_diversity(app, topics, users):
    for _ in range(5):
        add_activity(users["learner1"], topics["T1"], "reading")
    summary = diversity_summary(activity_counts(users["learner1"].id))
    assert summary["total"] == 5
    assert summary["low_diversity"] is True
    assert summary["dominant_activity"] == "reading"
    assert summary["dominant_share"] == 1.0


def test_balanced_history_is_not_low_diversity(app, topics, users):
    add_activity(users["learner1"], topics["T1"], "reading")
    add_activity(users["learner1"], topics["T1"], "coding")
    add_activity(users["learner1"], topics["T1"], "discussion")
    add_activity(users["learner1"], topics["T1"], "quiz")
    summary = diversity_summary(activity_counts(users["learner1"].id))
    assert summary["low_diversity"] is False
    assert summary["dominant_share"] == 0.25


def test_dominant_share_above_threshold_flags(app, topics, users):
    # 8 reading + 1 coding + 1 quiz = 80% reading > 70% threshold.
    for _ in range(8):
        add_activity(users["learner1"], topics["T1"], "reading")
    add_activity(users["learner1"], topics["T1"], "coding")
    add_activity(users["learner1"], topics["T1"], "quiz")
    summary = diversity_summary(activity_counts(users["learner1"].id))
    assert summary["low_diversity"] is True
    assert summary["dominant_activity"] == "reading"
