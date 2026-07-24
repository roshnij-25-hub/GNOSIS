"""
Syllabus router.

Handles the entire page-1 submission in one request: subject name, exam
date, syllabus file, and an OPTIONAL question-bank file. On success it
returns everything the plan page needs in one shot - topics, an already
-generated schedule, and how many question-bank questions were matched -
so the frontend can navigate straight to a populated plan page with no
extra "generate schedule" click required.

Contains NO business logic itself (per clean-architecture requirement) -
it only orchestrates calls into app.ai.syllabus_parser,
app.ai.question_bank_ingester, and app.services.schedule_service.
"""
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.core.config import SYLLABI_DIR, DEFAULT_DAILY_STUDY_MINUTES
from app.ai import syllabus_parser, priority_engine, question_bank_ingester
from app.ai.llm_client import LLMError
from app.services import schedule_service

router = APIRouter(prefix="/api/syllabus", tags=["syllabus"])


def _persist_topic_node(db: Session, subject_id: int, node: dict, level: str, parent_id: Optional[int]):
    """Recursively persist a parsed syllabus node and its children."""
    topic = models.Topic(
        subject_id=subject_id,
        parent_id=parent_id,
        name=node["name"],
        level=level,
        difficulty=float(node.get("difficulty", 3.0)),
        content_weight=float(node.get("content_weight", 0.1)),
        mastery_score=0.0,
    )
    db.add(topic)
    db.flush()  # get topic.id without committing

    child_key, child_level = {
        "unit": ("topics", "topic"),
        "topic": ("subtopics", "subtopic"),
    }.get(level, (None, None))

    if child_key:
        for child in node.get(child_key, []):
            _persist_topic_node(db, subject_id, child, child_level, topic.id)

    return topic


def _save_upload(upload: UploadFile, directory: Path) -> Path:
    dest_path = directory / f"{datetime.utcnow().timestamp()}_{upload.filename}"
    with dest_path.open("wb") as f:
        shutil.copyfileobj(upload.file, f)
    return dest_path


@router.post("/upload", response_model=schemas.UploadResult)
async def upload_syllabus(
    subject_name: str = Form(...),
    exam_date: Optional[datetime] = Form(None),
    daily_minutes: int = Form(DEFAULT_DAILY_STUDY_MINUTES),
    file: UploadFile = File(...),
    question_bank_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    """
    Upload a syllabus (+ optional question bank), parse both, persist the
    topic hierarchy and any matched question-bank questions, and
    immediately generate a full study schedule - all in one request.
    """
    # --- 1. Syllabus: save, extract, parse into hierarchy ---
    dest_path = _save_upload(file, SYLLABI_DIR)
    try:
        raw_text = syllabus_parser.extract_text_from_file(str(dest_path))
        structure = syllabus_parser.parse_syllabus_text(raw_text)
    except (ValueError, LLMError) as exc:
        raise HTTPException(status_code=422, detail=f"Syllabus parsing failed: {exc}") from exc

    subject = models.Subject(name=subject_name, exam_date=exam_date, raw_syllabus_path=str(dest_path))
    db.add(subject)
    db.flush()

    for unit in structure.get("units", []):
        _persist_topic_node(db, subject.id, unit, "unit", None)
    db.commit()

    all_topics = db.query(models.Topic).filter(models.Topic.subject_id == subject.id).all()
    if not all_topics:
        raise HTTPException(
            status_code=422,
            detail="The syllabus parser did not return any topics - check that the uploaded file "
                   "contains readable syllabus content.",
        )

    for topic in all_topics:
        topic.priority_score = priority_engine.compute_priority(
            difficulty=topic.difficulty,
            mastery_score=topic.mastery_score,
            content_weight=topic.content_weight,
            exam_date=subject.exam_date,
        )
    db.commit()

    # --- 2. Optional question bank: save, extract, match to topics, persist ---
    bank_questions_matched = 0
    if question_bank_file is not None:
        bank_path = _save_upload(question_bank_file, SYLLABI_DIR)
        try:
            bank_raw_text = syllabus_parser.extract_text_from_file(str(bank_path))
            leaf_topics = [
                {"id": t.id, "name": t.name} for t in all_topics if t.level in ("topic", "subtopic")
            ]
            matched = question_bank_ingester.ingest_question_bank(bank_raw_text, leaf_topics)
        except (ValueError, LLMError) as exc:
            # A bad question-bank file shouldn't sink the whole upload - the syllabus/plan
            # is still valid without it, so we surface this as a soft failure, not a 422.
            matched = []

        for item in matched:
            db.add(models.Question(
                topic_id=item["topic_id"],
                question_text=item["question_text"],
                difficulty=3.0,
                rubric_json=json.dumps(item.get("rubric", [])),
                source="user_bank",
                used=False,
            ))
        db.commit()
        bank_questions_matched = len(matched)

    # --- 3. Auto-generate the initial schedule so the plan page is ready immediately ---
    sessions = schedule_service.generate_schedule_for_subject(db, subject, daily_minutes)

    db.refresh(subject)
    all_topics = db.query(models.Topic).filter(models.Topic.subject_id == subject.id).all()

    return schemas.UploadResult(
        subject=subject,
        topics=all_topics,
        sessions=sessions,
        bank_questions_matched=bank_questions_matched,
    )


@router.get("/subjects", response_model=list[schemas.SubjectOut])
def list_subjects(db: Session = Depends(get_db)):
    return db.query(models.Subject).all()


@router.get("/topics/{subject_id}", response_model=list[schemas.TopicOut])
def get_topics(subject_id: int, db: Session = Depends(get_db)):
    topics = db.query(models.Topic).filter(models.Topic.subject_id == subject_id).all()
    if not topics:
        raise HTTPException(status_code=404, detail="No topics found for this subject.")
    return topics
