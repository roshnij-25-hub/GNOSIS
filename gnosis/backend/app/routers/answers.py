"""
Answers router.

This is the endpoint that closes the Gnosis feedback loop:
  (photo OR typed answer) -> [OCR if photo] -> LLM grading -> mastery
  update -> revision date -> priority recalculation -> preparedness readout

All the actual logic lives in app.ai.vision / answer_evaluator /
revision_engine / priority_engine - this router only sequences the calls
and persists results, per the clean-architecture requirement.
"""
import json
import shutil
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.core.config import ANSWERS_DIR
from app.ai import vision, answer_evaluator, revision_engine, priority_engine, question_generator
from app.ai.llm_client import LLMError

router = APIRouter(prefix="/api/answers", tags=["answers"])


def _preparedness_label(mastery_score: float) -> str:
    """Human-readable readout of how prepared the student appears to be on this topic."""
    if mastery_score >= 0.8:
        return "Well prepared"
    if mastery_score >= 0.5:
        return "Partially prepared - some gaps remain"
    return "Not yet prepared - this topic needs more work"


@router.post("/submit", response_model=schemas.AnswerEvaluationOut)
async def submit_answer(
    question_id: int = Form(...),
    file: Optional[UploadFile] = File(None),
    typed_answer: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    question = db.get(models.Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    if not file and not (typed_answer and typed_answer.strip()):
        raise HTTPException(
            status_code=422,
            detail="Provide either a photo of your handwritten answer or a typed answer.",
        )

    image_path: Optional[str] = None

    if typed_answer and typed_answer.strip():
        # Typed path: no OCR needed, so confidence is trivially 1.0 - the
        # grader still applies the same rubric-based semantic grading.
        answer_text = typed_answer.strip()
        confidence = 1.0
    else:
        dest_path = ANSWERS_DIR / f"{datetime.utcnow().timestamp()}_{file.filename}"
        with dest_path.open("wb") as f:
            shutil.copyfileobj(file.file, f)
        image_path = str(dest_path)

        try:
            ocr_result = vision.extract_answer_text(image_path)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        if not ocr_result["text"].strip():
            raise HTTPException(
                status_code=422,
                detail="OCR could not extract any text from this image. Try a clearer photo, "
                       "better lighting, or type your answer instead.",
            )
        answer_text = ocr_result["text"]
        confidence = ocr_result["confidence"]

    # Grade semantically against the rubric
    rubric = question_generator.rubric_from_json(question.rubric_json)
    try:
        grading = answer_evaluator.evaluate_answer(
            question_text=question.question_text,
            rubric=rubric,
            ocr_text=answer_text,
            ocr_confidence=confidence,
        )
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    submission = models.AnswerSubmission(
        question_id=question.id,
        image_path=image_path,
        ocr_text=answer_text,
        ocr_confidence=confidence,
        score=grading["score"],
        feedback=grading["feedback"],
        missed_points_json=json.dumps(grading.get("missed_points", [])),
    )
    db.add(submission)

    # Update mastery (EMA-blended, not overwritten)
    topic = db.get(models.Topic, question.topic_id)
    old_mastery = topic.mastery_score
    max_score = grading.get("max_score", 10.0)
    new_mastery = revision_engine.update_mastery(old_mastery, grading["score"], max_score)
    topic.mastery_score = new_mastery

    db.add(models.MasteryHistory(
        topic_id=topic.id,
        old_score=old_mastery,
        new_score=new_mastery,
        reason="answer_evaluation",
    ))

    # Recalculate revision date (Learning Science layer)
    topic.next_revision_at = revision_engine.next_revision_date(new_mastery)

    # Recalculate this topic's priority (Priority Engine)
    subject = db.get(models.Subject, topic.subject_id)
    topic.priority_score = priority_engine.compute_priority(
        difficulty=topic.difficulty,
        mastery_score=new_mastery,
        content_weight=topic.content_weight,
        exam_date=subject.exam_date if subject else None,
    )

    db.commit()
    db.refresh(submission)

    return schemas.AnswerEvaluationOut(
        id=submission.id,
        question_id=submission.question_id,
        ocr_text=submission.ocr_text,
        ocr_confidence=submission.ocr_confidence,
        score=submission.score,
        feedback=submission.feedback,
        mastery_score=new_mastery,
        preparedness_label=_preparedness_label(new_mastery),
    )
