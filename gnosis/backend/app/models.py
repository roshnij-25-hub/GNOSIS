"""
ORM models for Gnosis.

Design notes:
- Topic hierarchy (Unit / Chapter / Topic / Subtopic) is modeled as a single
  self-referential `Topic` table with a `level` field rather than four
  separate tables. This is a deliberate simplification: the recursive
  structure is identical at every level, so a parent_id + level column
  gives the same querying power with far less duplication - and it makes
  the priority/scheduling engine's queries uniform (it just walks Topic
  rows regardless of depth).
- `user_id` is intentionally omitted from every table for the MVP (single
  user, no auth). To extend to multi-user later, add a `user_id` FK to
  Subject and cascade filtering through subject_id everywhere else - no
  other structural change is required.
"""
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import relationship

from app.database import Base


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    exam_date = Column(DateTime, nullable=True)  # drives exam_urgency factor
    raw_syllabus_path = Column(String, nullable=True)  # uploaded file path
    created_at = Column(DateTime, default=datetime.utcnow)

    topics = relationship("Topic", back_populates="subject", cascade="all, delete-orphan")


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    parent_id = Column(Integer, ForeignKey("topics.id"), nullable=True)

    name = Column(String, nullable=False)
    level = Column(String, default="topic")  # unit | chapter | topic | subtopic
    difficulty = Column(Float, default=3.0)  # 1-5 scale, set by parser/LLM
    content_weight = Column(Float, default=0.1)  # relative share of syllabus, 0-1

    mastery_score = Column(Float, default=0.0)  # 0-1, updated by evaluation engine
    priority_score = Column(Float, default=0.0)  # recalculated by priority engine
    marked_prepared = Column(Boolean, default=False)  # student's own "I've studied this" checkmark

    last_studied_at = Column(DateTime, nullable=True)
    next_revision_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    subject = relationship("Subject", back_populates="topics")
    children = relationship("Topic", backref="parent", remote_side=[id])
    study_sessions = relationship("StudySession", back_populates="topic", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="topic", cascade="all, delete-orphan")
    mastery_history = relationship("MasteryHistory", back_populates="topic", cascade="all, delete-orphan")


class StudySession(Base):
    __tablename__ = "study_sessions"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)

    planned_date = Column(DateTime, nullable=True)
    planned_minutes = Column(Integer, default=30)
    status = Column(String, default="planned")  # planned | completed | skipped

    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    topic = relationship("Topic", back_populates="study_sessions")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)

    question_text = Column(Text, nullable=False)
    difficulty = Column(Float, default=3.0)
    rubric_json = Column(Text, nullable=True)  # JSON-encoded list of key points for grading
    source = Column(String, default="ai_generated")  # "ai_generated" | "user_bank"
    used = Column(Boolean, default=False)  # whether this question has already been asked

    created_at = Column(DateTime, default=datetime.utcnow)

    topic = relationship("Topic", back_populates="questions")
    submissions = relationship("AnswerSubmission", back_populates="question", cascade="all, delete-orphan")


class AnswerSubmission(Base):
    __tablename__ = "answer_submissions"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)

    image_path = Column(String, nullable=True)
    ocr_text = Column(Text, nullable=True)
    ocr_confidence = Column(Float, nullable=True)  # 0-1, average Tesseract confidence; 1.0 for typed answers

    score = Column(Float, nullable=True)  # 0-10
    feedback = Column(Text, nullable=True)
    missed_points_json = Column(Text, nullable=True)  # JSON list of missed rubric points

    created_at = Column(DateTime, default=datetime.utcnow)

    question = relationship("Question", back_populates="submissions")


class MasteryHistory(Base):
    """Audit trail of mastery changes, used by analytics and the revision engine."""
    __tablename__ = "mastery_history"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)

    old_score = Column(Float)
    new_score = Column(Float)
    reason = Column(String)  # e.g. "answer_evaluation", "manual_override"
    created_at = Column(DateTime, default=datetime.utcnow)

    topic = relationship("Topic", back_populates="mastery_history")


class UserPreference(Base):
    """Single-row table (id always 1) holding behavioral/session preferences."""
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    daily_study_minutes = Column(Integer, default=180)
    preferred_session_minutes = Column(Integer, default=45)
    completed_session_count = Column(Integer, default=0)
    skipped_session_count = Column(Integer, default=0)
