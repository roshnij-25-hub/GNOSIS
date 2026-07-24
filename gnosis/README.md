# Gnosis - MVP

An interdisciplinary adaptive learning system: syllabus → prioritized study plan →
active-retrieval questions → camera-based handwritten answer grading → mastery update →
replanning.

## What's inside

```
gnosis/
  backend/     FastAPI + SQLAlchemy + SQLite + AI service layer
  frontend/    Next.js (App Router) + TypeScript + Tailwind
```

## Prerequisites

- Python 3.11+
- Node.js 18+
- Tesseract OCR installed on your system:
  - Linux: `sudo apt install tesseract-ocr`
  - Mac: `brew install tesseract`
  - Windows: install from https://github.com/UB-Mannheim/tesseract/wiki and add to PATH
- A Groq API key (used for syllabus parsing, question generation, answer grading) - get one
  free, no credit card required, at https://console.groq.com/keys. Groq's API is
  OpenAI-SDK-compatible, so the backend talks to it via the `openai` Python package pointed
  at `https://api.groq.com/openai/v1`. The free tier is rate-limited (requests/tokens per
  minute and per day) rather than spend-limited, which is plenty for a 2-day build and demo.

## Running it

### Windows one-click option

Double-click **`run.bat`** in this folder. It opens two windows (backend + frontend),
installs dependencies on first run, and creates `backend/.env` for you from the example
file the first time (it'll pop open Notepad so you can paste your Groq key in - save and
close Notepad, then re-run `run.bat`).

You can also run each piece individually by double-clicking `backend/run_backend.bat` or
`frontend/run_frontend.bat` directly.

If you'd rather run things manually yourself (or you're on Mac/Linux), see below.

### Manual setup

#### 1. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
export GROQ_API_KEY=gsk_...   # Windows: $env:GROQ_API_KEY="gsk_..."
uvicorn app.main:app --reload --port 8000
```

Visit http://localhost:8000/docs to see and test every endpoint directly (auto-generated
Swagger UI - useful for debugging without the frontend).

#### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Visit http://localhost:3000.

Note: `npm run build`/`npm run dev` fetches Fraunces / IBM Plex fonts from Google Fonts at
build time - make sure you have normal internet access when you first build.

## The core loop, end to end

1. `/upload` - upload a syllabus (PDF, image, or .txt) + subject name + optional exam date
2. Gnosis parses it into Unit → Topic → Subtopic with difficulty + content-weight estimates
3. `/plan` - see topics ranked by priority score; click "Generate / refresh schedule" to get
   a day-by-day plan that respects a daily time budget and a cognitive-load cap
4. Mark a session "done" or "skip" as you go
5. Click "Study this topic" on any topic card → generate a question → photograph your
   handwritten answer → Gnosis OCRs it and grades it semantically against a rubric
6. Mastery updates, next revision date is set, priority recalculates automatically
7. `/analytics` - see overall mastery, weakest/strongest topics, completion rate



## Known limitations

- Tesseract is a printed-text OCR engine, not a handwriting-specialized one. It will
  struggle with math notation, symbols, and messy handwriting. The grading prompt is
  written to be lenient when OCR confidence is low, and the UI surfaces a low-confidence
  warning to the student - but this is a mitigation, not a fix. If your demo answers
  involve heavy notation, write clearly and test ahead of time.
- The priority formula and scheduler are transparent weighted heuristics, not a full
  constraint solver - appropriate and defensible for an MVP, but say so plainly rather
  than overclaiming "optimization" if asked technical questions.
- Groq's free tier is rate-limited (~30 requests/minute on `llama-3.3-70b-versatile`, plus a
  daily request cap), not token-limited. This is comfortable for interactive use (uploading
  a syllabus, generating one question at a time, grading one answer at a time) but if you
  write a script that hammers the API in a tight loop (e.g. auto-generating questions for
  every topic at once) you can hit a 429. If that happens, add a short delay between calls -
  no code changes needed beyond that for a demo-scale project.
