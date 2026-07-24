"""
Study router.

Handles the student's check-in actions ("I completed this topic" /
"I skipped this session"). Updates topic.last_studied_at and the
UserPreference behavioral counters, which the (lightweight) behavioral
layer uses to inform preferred_session_minutes over time.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/study", tags=["study"])


@router.post("/mark-prepared", response_model=schemas.TopicOut)
def mark_prepared(payload: schemas.MarkPreparedRequest, db: Session = Depends(get_db)):
    """
    The checkmark action: student says "I've studied this topic."
    Sets Topic.marked_prepared and last_studied_at. The frontend follows
    this call by navigating to the study/question page for verification -
    this endpoint only records the checkmark itself.
    """
    topic = db.get(models.Topic, payload.topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found.")

    topic.marked_prepared = payload.prepared
    if payload.prepared:
        topic.last_studied_at = datetime.utcnow()

    db.commit()
    db.refresh(topic)
    return topic


def _get_or_create_prefs(db: Session) -> models.UserPreference:
    prefs = db.query(models.UserPreference).first()
    if not prefs:
        prefs = models.UserPreference(id=1)
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    return prefs


@router.post("/complete", response_model=schemas.StudySessionOut)
def complete_session(payload: schemas.CompleteSessionRequest, db: Session = Depends(get_db)):
    session = db.get(models.StudySession, payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    session.status = "completed"
    session.completed_at = datetime.utcnow()

    topic = db.get(models.Topic, session.topic_id)
    topic.last_studied_at = datetime.utcnow()

    prefs = _get_or_create_prefs(db)
    prefs.completed_session_count += 1

    db.commit()
    db.refresh(session)
    return session


@router.post("/skip", response_model=schemas.StudySessionOut)
def skip_session(payload: schemas.CompleteSessionRequest, db: Session = Depends(get_db)):
    session = db.get(models.StudySession, payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    session.status = "skipped"
    prefs = _get_or_create_prefs(db)
    prefs.skipped_session_count += 1

    # Simple behavioral adaptation: if the student skips often, shorten
    # the preferred session length for future scheduling.
    if prefs.skipped_session_count > 0 and prefs.skipped_session_count % 3 == 0:
        prefs.preferred_session_minutes = max(15, prefs.preferred_session_minutes - 10)

    db.commit()
    db.refresh(session)
    return session
