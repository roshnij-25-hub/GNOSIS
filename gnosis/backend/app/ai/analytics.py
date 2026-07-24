"""
Analytics module.

Unlike the other AI modules, this one does read from the DB directly
(it's fundamentally an aggregation layer, not a pure prediction model).
It is still kept isolated here rather than inline in a router so that
the aggregation logic can be tested and reused independently of any
specific endpoint.
"""
from sqlalchemy.orm import Session

from app import models


def get_trend(topic: models.Topic) -> str:
    """Compare the two most recent mastery_history entries to label a trend."""
    history = sorted(topic.mastery_history, key=lambda h: h.created_at)
    if len(history) < 2:
        return "stable"
    latest, previous = history[-1], history[-2]
    if latest.new_score > previous.new_score + 0.02:
        return "improving"
    if latest.new_score < previous.new_score - 0.02:
        return "declining"
    return "stable"


def build_analytics_summary(db: Session) -> dict:
    topics = db.query(models.Topic).filter(models.Topic.level.in_(["topic", "subtopic"])).all()
    prefs = db.query(models.UserPreference).first()

    if not topics:
        return {
            "overall_mastery": 0.0,
            "weak_topics": [],
            "strong_topics": [],
            "sessions_completed": 0,
            "sessions_skipped": 0,
            "completion_rate": 0.0,
        }

    overall_mastery = round(sum(t.mastery_score for t in topics) / len(topics), 4)

    scored = [
        {
            "topic_id": t.id,
            "name": t.name,
            "mastery_score": t.mastery_score,
            "priority_score": t.priority_score,
            "trend": get_trend(t),
        }
        for t in topics
    ]
    weak = sorted(scored, key=lambda x: x["mastery_score"])[:5]
    strong = sorted(scored, key=lambda x: -x["mastery_score"])[:5]

    completed = prefs.completed_session_count if prefs else 0
    skipped = prefs.skipped_session_count if prefs else 0
    total = completed + skipped
    completion_rate = round(completed / total, 4) if total else 0.0

    return {
        "overall_mastery": overall_mastery,
        "weak_topics": weak,
        "strong_topics": strong,
        "sessions_completed": completed,
        "sessions_skipped": skipped,
        "completion_rate": completion_rate,
    }
