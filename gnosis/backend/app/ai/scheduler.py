"""
Scheduler.

Responsibility: turn a ranked list of topics (by priority_score) into a
concrete day-by-day sequence of study sessions, subject to:
  - a daily study-time budget (Operations Research: knapsack-style greedy)
  - a cognitive-load constraint: never schedule more than
    MAX_CONTINUOUS_HARD_MINUTES of difficulty>=4 material back-to-back
    without a break block.

This is a greedy allocator, not a full ILP solver - appropriate for an
MVP where topics/day counts are small and priority order is the dominant
signal. Swapping in a proper OR solver (e.g. constraint programming)
later would only require replacing `build_schedule`, since callers only
depend on its return shape.
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any

from app.core.config import (
    MAX_CONTINUOUS_HARD_MINUTES,
    BREAK_MINUTES_AFTER_HARD_BLOCK,
    DEFAULT_DAILY_STUDY_MINUTES,
)

HARD_DIFFICULTY_THRESHOLD = 4.0


def _session_minutes(difficulty: float) -> int:
    """Harder topics get longer focused sessions; easy ones get shorter ones."""
    if difficulty >= 4:
        return 45
    if difficulty >= 2.5:
        return 30
    return 20


def build_schedule(
    ranked_topics: List[Dict[str, Any]],
    daily_minutes: int = DEFAULT_DAILY_STUDY_MINUTES,
    start_date: datetime | None = None,
) -> List[Dict[str, Any]]:
    """
    Args:
        ranked_topics: list of dicts with keys: topic_id, difficulty, priority_score
                       already sorted descending by priority_score by the caller.
        daily_minutes: total study budget per day.
        start_date: date to start scheduling from (defaults to today).

    Returns:
        list of dicts: {topic_id, planned_date, planned_minutes}
    """
    start_date = start_date or datetime.utcnow()
    schedule: List[Dict[str, Any]] = []

    day_offset = 0
    minutes_used_today = 0
    continuous_hard_minutes = 0

    for topic in ranked_topics:
        session_len = _session_minutes(topic["difficulty"])
        is_hard = topic["difficulty"] >= HARD_DIFFICULTY_THRESHOLD

        # Enforce cognitive-load cap: insert a break by rolling to a
        # "virtual" gap (we simply stop counting continuous hard time,
        # simulated by requiring next session's minutes_used_today to
        # advance past a break window before another hard block).
        if is_hard and continuous_hard_minutes + session_len > MAX_CONTINUOUS_HARD_MINUTES:
            minutes_used_today += BREAK_MINUTES_AFTER_HARD_BLOCK
            continuous_hard_minutes = 0

        # Roll over to next day if today's budget is exhausted.
        if minutes_used_today + session_len > daily_minutes:
            day_offset += 1
            minutes_used_today = 0
            continuous_hard_minutes = 0

        planned_date = start_date + timedelta(days=day_offset)
        schedule.append({
            "topic_id": topic["topic_id"],
            "planned_date": planned_date,
            "planned_minutes": session_len,
        })

        minutes_used_today += session_len
        continuous_hard_minutes = continuous_hard_minutes + session_len if is_hard else 0

    return schedule
