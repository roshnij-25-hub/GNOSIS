"""
Questions router.

Two ways a question reaches the student:
  - POST /next: the primary flow triggered right after a topic is marked
    "prepared". Prefers an unused question from the student's own
    question bank (matched to this topic at upload time); falls back to
    generating a fresh AI question only if the bank has nothing left.
  - POST /generate: explicit "give me another practice question" - always
    AI-generated, for extra practice beyond the bank.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.ai import question_generator
from app.ai.llm_client import LLMError

router = APIRouter(prefix="/api/questions", tags=["questions"])


@router.post("/next", response_model=schemas.QuestionOut)
def next_question(payload: schemas.NextQuestionRequest, db: Session = Depends(get_db)):
    topic = db.get(models.Topic, payload.topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found.")

    # Prefer the student's own question bank first.
    bank_question = (
        db.query(models.Question)
        .filter(
            models.Question.topic_id == topic.id,
            models.Question.source == "user_bank",
            models.Question.used == False,  # noqa: E712
        )
        .order_by(models.Question.id)
        .first()
    )
    if bank_question:
        bank_question.used = True
        db.commit()
        db.refresh(bank_question)
        return bank_question

    # Fall back to generating one.
    try:
        generated = question_generator.generate_questions(topic.name, topic.difficulty, count=1)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    item = generated[0]
    q = models.Question(
        topic_id=topic.id,
        question_text=item["question_text"],
        difficulty=float(item.get("difficulty", topic.difficulty)),
        rubric_json=question_generator.rubric_to_json(item.get("rubric", [])),
        source="ai_generated",
        used=True,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


@router.post("/generate", response_model=list[schemas.QuestionOut])
def generate_questions(payload: schemas.GenerateQuestionRequest, db: Session = Depends(get_db)):
    """Explicit AI-generated practice question(s), bypassing the question bank."""
    topic = db.get(models.Topic, payload.topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found.")

    try:
        generated = question_generator.generate_questions(topic.name, topic.difficulty, payload.count)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    questions = []
    for item in generated:
        q = models.Question(
            topic_id=topic.id,
            question_text=item["question_text"],
            difficulty=float(item.get("difficulty", topic.difficulty)),
            rubric_json=question_generator.rubric_to_json(item.get("rubric", [])),
            source="ai_generated",
            used=True,
        )
        db.add(q)
        questions.append(q)

    db.commit()
    for q in questions:
        db.refresh(q)
    return questions


@router.get("/topic/{topic_id}", response_model=list[schemas.QuestionOut])
def list_questions(topic_id: int, db: Session = Depends(get_db)):
    return db.query(models.Question).filter(models.Question.topic_id == topic_id).all()
