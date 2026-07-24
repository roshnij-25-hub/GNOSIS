"""
Pydantic schemas (API request/response contracts).

Kept separate from ORM models on purpose (clean architecture): routers
never return SQLAlchemy objects directly, they always pass through one
of these schemas, so DB schema changes don't silently change API contracts.
"""
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict


# ---------- Subject ----------

class SubjectCreate(BaseModel):
    name: str
    exam_date: Optional[datetime] = None


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    exam_date: Optional[datetime]
    created_at: datetime


# ---------- Topic ----------

class TopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subject_id: int
    parent_id: Optional[int]
    name: str
    level: str
    difficulty: float
    content_weight: float
    mastery_score: float
    priority_score: float
    marked_prepared: bool
    last_studied_at: Optional[datetime]
    next_revision_at: Optional[datetime]


class MarkPreparedRequest(BaseModel):
    topic_id: int
    prepared: bool = True


class TopicTreeNode(TopicOut):
    children: List["TopicTreeNode"] = []


# ---------- Study Plan ----------

class StudySessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    topic_id: int
    planned_date: Optional[datetime]
    planned_minutes: int
    status: str


class CompleteSessionRequest(BaseModel):
    session_id: int


# ---------- Question ----------

class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    topic_id: int
    question_text: str
    difficulty: float
    source: str


class GenerateQuestionRequest(BaseModel):
    topic_id: int
    count: int = 1


class NextQuestionRequest(BaseModel):
    topic_id: int


class UploadResult(BaseModel):
    """Returned right after syllabus (+ optional question bank) upload:
    topics, the auto-generated schedule, and how many bank questions were matched."""
    subject: SubjectOut
    topics: List[TopicOut]
    sessions: List[StudySessionOut]
    bank_questions_matched: int


# ---------- Answer submission / evaluation ----------

class AnswerEvaluationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    question_id: int
    ocr_text: Optional[str]
    ocr_confidence: Optional[float]
    score: Optional[float]
    feedback: Optional[str]
    mastery_score: float
    preparedness_label: str


# ---------- Analytics ----------

class TopicAnalytics(BaseModel):
    topic_id: int
    name: str
    mastery_score: float
    priority_score: float
    trend: str  # "improving" | "declining" | "stable"


class AnalyticsSummary(BaseModel):
    overall_mastery: float
    weak_topics: List[TopicAnalytics]
    strong_topics: List[TopicAnalytics]
    sessions_completed: int
    sessions_skipped: int
    completion_rate: float
