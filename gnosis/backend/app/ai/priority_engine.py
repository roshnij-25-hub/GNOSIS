"""
Priority Engine.

This is where "Operations Research" and "student weakness" concretely
meet: every topic gets a single normalized priority_score in [0, 1]
computed from four weighted, normalized factors. No hidden heuristics -
the weights live in app.core.config.PRIORITY_WEIGHTS so they can be
justified and tuned without touching this logic.

Pure functions only - this module never touches the DB directly, so it
can be unit tested with plain dicts/numbers.
"""
from datetime import datetime
from typing import Optional

from app.core.config import PRIORITY_WEIGHTS


def _normalize_urgency(exam_date: Optional[datetime], now: Optional[datetime] = None) -> float:
    """
    Convert days-until-exam into an urgency score in [0, 1].
    No exam date set -> neutral urgency (0.5) rather than 0, so topics in
    subjects without a declared exam date aren't unfairly deprioritized.
    """
    if exam_date is None:
        return 0.5
    now = now or datetime.utcnow()
    days_left = (exam_date - now).days
    if days_left <= 1:
        return 1.0
    if days_left >= 60:
        return 0.1
    # linear decay between 60 days (0.1) and 1 day (1.0)
    return round(1.0 - ((days_left - 1) / 59) * 0.9, 4)


def compute_priority(
    difficulty: float,           # 1-5
    mastery_score: float,        # 0-1
    content_weight: float,       # 0-1
    exam_date: Optional[datetime] = None,
    now: Optional[datetime] = None,
) -> float:
    """
    Compute a single normalized priority score in [0, 1] for one topic.

    weakness factor = 1 - mastery_score (the less mastered, the higher priority)
    difficulty factor = (difficulty - 1) / 4, normalized to 0-1
    """
    urgency = _normalize_urgency(exam_date, now)
    difficulty_norm = max(0.0, min(1.0, (difficulty - 1) / 4))
    weakness = max(0.0, min(1.0, 1.0 - mastery_score))
    content_weight_norm = max(0.0, min(1.0, content_weight))

    score = (
        PRIORITY_WEIGHTS["exam_urgency"] * urgency
        + PRIORITY_WEIGHTS["difficulty"] * difficulty_norm
        + PRIORITY_WEIGHTS["weakness"] * weakness
        + PRIORITY_WEIGHTS["content_weight"] * content_weight_norm
    )
    return round(min(1.0, max(0.0, score)), 4)


def priority_label(score: float) -> str:
    """Map a numeric priority score to a human-readable band for the UI."""
    if score >= 0.66:
        return "Study immediately"
    if score >= 0.4:
        return "Study next"
    return "Revise later"
