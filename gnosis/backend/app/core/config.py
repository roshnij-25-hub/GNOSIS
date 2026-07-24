"""
Central configuration for Gnosis backend.

All tunable constants live here so that priority weights, storage paths,
and model names are never hardcoded inside business logic files.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env (if present) before reading any environment variables below,
# so the API key can be set once in a file instead of re-exported every terminal session.
load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

# --- Paths -------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/
STORAGE_DIR = BASE_DIR / "storage"
SYLLABI_DIR = STORAGE_DIR / "syllabi"
ANSWERS_DIR = STORAGE_DIR / "answers"
DB_PATH = BASE_DIR / "gnosis.db"

SYLLABI_DIR.mkdir(parents=True, exist_ok=True)
ANSWERS_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = f"sqlite:///{DB_PATH}"

# --- LLM ------------------------------------------------------------------
# Groq API key must be set as an environment variable before running
# the server: export GROQ_API_KEY=gsk_...
# Groq's API is OpenAI-SDK-compatible, so it's accessed via the openai
# Python package pointed at Groq's base URL rather than a Groq-specific SDK.
# Groq's free tier requires no credit card - it's rate-limited (requests/
# tokens per minute and per day), not spend-limited, which is why it's a
# good fit for a zero-budget student project.
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
LLM_MODEL = "llama-3.3-70b-versatile"  # strong general-purpose open model on Groq's free tier
LLM_MAX_TOKENS = 2000

# --- Priority Engine weights ------------------------------------------
# Priority = normalized weighted sum of these factors, each scaled 0-1.
# These are exposed here (not buried in code) so they can be tuned without
# touching business logic, and so the report/viva can point to explicit,
# justified weights instead of "vibes".
PRIORITY_WEIGHTS = {
    "exam_urgency": 0.35,     # how soon the exam is
    "difficulty": 0.20,       # intrinsic topic difficulty (1-5 scale, normalized)
    "weakness": 0.30,         # 1 - mastery_score (student's demonstrated gap)
    "content_weight": 0.15,   # how much of the syllabus this topic represents
}

# --- Cognitive load constraints (Scheduler) ----------------------------
MAX_CONTINUOUS_HARD_MINUTES = 90   # cap on continuous high-difficulty study
BREAK_MINUTES_AFTER_HARD_BLOCK = 15
DEFAULT_DAILY_STUDY_MINUTES = 180

# --- Revision / spaced repetition intervals (days), indexed by mastery band
# mastery >= 0.85 -> long gap; mastery >= 0.6 -> medium; else -> short
REVISION_INTERVALS = {
    "high_mastery": 7,
    "medium_mastery": 3,
    "low_mastery": 1,
}
