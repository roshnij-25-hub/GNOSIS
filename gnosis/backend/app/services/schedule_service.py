"""
Schedule service.

Extracted out of the router layer because two entry points need the exact
same "recalculate priorities, then build+persist a schedule" logic:
  1. Syllabus upload - auto-generates the initial plan immediately, so the
     student lands on the plan page with a real schedule already waiting,
     not an empty page requiring an extra click.
  2. The manual "regenerate schedule" endpoint - used later, e.g. after a
     batch of mastery updates, to replan.
Routers stay thin; this is where the actual orchestration of
priority_engine + scheduler + persistence lives.
"""
from sqlalchemy.orm import Session

from app import models
from app.ai import priority_engine, scheduler
from app.core.config import DEFAULT_DAILY_STUDY_MINUTES


def recalculate_priorities(db: Session, subject: models.Subject) -> list[models.Topic]:
    """Recompute priority_score for every topic/subtopic in this subject."""
    topics = (
        db.query(models.Topic)
        .filter(models.Topic.subject_id == subject.id, models.Topic.level.in_(["topic", "subtopic"]))
        .all()
    )
    for topic in topics:
        topic.priority_score = priority_engine.compute_priority(
            difficulty=topic.difficulty,
            mastery_score=topic.mastery_score,
            content_weight=topic.content_weight,
            exam_date=subject.exam_date,
        )
    db.commit()
    return topics


def generate_schedule_for_subject(
    db: Session,
    subject: models.Subject,
    daily_minutes: int = DEFAULT_DAILY_STUDY_MINUTES,
) -> list[models.StudySession]:
    """
    Recalculate priorities, then build and persist a fresh study schedule,
    replacing any previously-planned (not-yet-completed/skipped) sessions.
    """
    topics = recalculate_priorities(db, subject)
    ranked = sorted(
        [{"topic_id": t.id, "difficulty": t.difficulty, "priority_score": t.priority_score} for t in topics],
        key=lambda x: -x["priority_score"],
    )

    topic_ids = [t.id for t in topics]
    db.query(models.StudySession).filter(
        models.StudySession.topic_id.in_(topic_ids),
        models.StudySession.status == "planned",
    ).delete(synchronize_session=False)

    plan = scheduler.build_schedule(ranked, daily_minutes=daily_minutes)

    sessions = []
    for item in plan:
        session = models.StudySession(
            topic_id=item["topic_id"],
            planned_date=item["planned_date"],
            planned_minutes=item["planned_minutes"],
            status="planned",
        )
        db.add(session)
        sessions.append(session)

    db.commit()
    for s in sessions:
        db.refresh(s)
    return sessions
