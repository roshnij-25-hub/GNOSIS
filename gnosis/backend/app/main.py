"""
Gnosis backend entrypoint.

Run with:
    cd backend
    uvicorn app.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app import models  # noqa: F401 - ensures models are registered before create_all
from app.routers import syllabus, schedule, study, questions, answers, analytics

# Create all tables on startup (fine for single-user SQLite MVP; use
# Alembic migrations if/when this grows into a multi-user product).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Gnosis API",
    description="Interdisciplinary adaptive learning system - backend API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(syllabus.router)
app.include_router(schedule.router)
app.include_router(study.router)
app.include_router(questions.router)
app.include_router(answers.router)
app.include_router(analytics.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "gnosis-backend"}
