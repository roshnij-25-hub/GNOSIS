"""
Schedule router.

Thin wrapper over app.services.schedule_service - the manual "recalculate"
and "regenerate schedule" endpoints, used after the initial auto-generated
plan (created at upload time) needs refreshing, e.g. after several mastery
updates change the priority ranking.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import schedule_service
from app.core.config import DEFAULT_DAILY_STUDY_MINUTES

router = APIRouter(prefix="/api/schedule", tags=["schedule"])


@router.post("/recalculate/{subject_id}", response_model=list[schemas.TopicOut])
def recalculate_priority(subject_id: int, db: Session = Depends(get_db)):
    subject = db.get(models.Subject, subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found.")
    return schedule_service.recalculate_priorities(db, subject)


@router.post("/generate/{subject_id}", response_model=list[schemas.StudySessionOut])
def generate_schedule(subject_id: int, daily_minutes: int = DEFAULT_DAILY_STUDY_MINUTES, db: Session = Depends(get_db)):
    subject = db.get(models.Subject, subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found.")
    return schedule_service.generate_schedule_for_subject(db, subject, daily_minutes)


@router.get("/{subject_id}", response_model=list[schemas.StudySessionOut])
def get_schedule(subject_id: int, db: Session = Depends(get_db)):
    topic_ids = [t.id for t in db.query(models.Topic).filter(models.Topic.subject_id == subject_id).all()]
    return (
        db.query(models.StudySession)
        .filter(models.StudySession.topic_id.in_(topic_ids))
        .order_by(models.StudySession.planned_date)
        .all()
    )
