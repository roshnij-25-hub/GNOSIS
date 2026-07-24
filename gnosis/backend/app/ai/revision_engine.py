"""
Revision Engine (Learning Science layer).

Responsibility: decide WHEN a topic should next be revisited, based on
its current mastery score, using a simple spaced-repetition banding
(not a full SM-2 algorithm - appropriate for MVP scope, and swappable
later since callers only depend on `next_revision_date`).
"""
from datetime import datetime, timedelta

from app.core.config import REVISION_INTERVALS


def next_revision_date(mastery_score: float, now: datetime | None = None) -> datetime:
    """
    Map mastery_score (0-1) to a revision interval band and return the
    next revision datetime.
    """
    now = now or datetime.utcnow()
    if mastery_score >= 0.85:
        days = REVISION_INTERVALS["high_mastery"]
    elif mastery_score >= 0.6:
        days = REVISION_INTERVALS["medium_mastery"]
    else:
        days = REVISION_INTERVALS["low_mastery"]
    return now + timedelta(days=days)


def update_mastery(old_score: float, answer_score: float, max_score: float = 10.0) -> float:
    """
    Blend the new answer performance into the running mastery score.

    Uses an exponential-moving-average style update (not a raw overwrite)
    so mastery reflects a trend across multiple submissions rather than
    being fully reset by a single lucky/unlucky answer.
    """
    normalized_answer = max(0.0, min(1.0, answer_score / max_score))
    alpha = 0.6  # weight given to the newest performance
    new_score = alpha * normalized_answer + (1 - alpha) * old_score
    return round(max(0.0, min(1.0, new_score)), 4)
