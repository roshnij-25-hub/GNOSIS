"""
Syllabus parsing.

Responsibility: turn an uploaded file (PDF, image, or raw text) into a
structured hierarchy of Unit -> Chapter/Topic -> Subtopic, each with a
difficulty estimate (1-5) and a content_weight estimate (0-1, relative
share of the subject).

Kept independent from OCR used for handwritten answers (see vision.py) -
syllabi are typically printed/typed text, so PDF text extraction or
Tesseract on printed text is used here, not the handwriting path.
"""
import json
from pathlib import Path

import pypdf
import pytesseract
from PIL import Image

from app.ai.llm_client import call_llm_json, LLMError

_SYSTEM_PROMPT = """You are an academic syllabus structuring engine.
Given raw syllabus text, extract a hierarchical structure of Units, Topics, and Subtopics.
For each node, estimate:
- difficulty: float 1-5 (5 = hardest)
- content_weight: float 0-1, relative share of the whole subject's content (weights of siblings need not sum to exactly 1, they are renormalized later)

Return ONLY valid JSON (no markdown fences, no commentary) matching this exact schema:
{
  "units": [
    {
      "name": "string",
      "difficulty": 3.0,
      "content_weight": 0.3,
      "topics": [
        {
          "name": "string",
          "difficulty": 3.0,
          "content_weight": 0.5,
          "subtopics": [
            {"name": "string", "difficulty": 3.0, "content_weight": 0.3}
          ]
        }
      ]
    }
  ]
}
"""


def extract_text_from_file(file_path: str) -> str:
    """Extract raw text from an uploaded syllabus file (pdf, image, or txt)."""
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        reader = pypdf.PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if suffix in (".png", ".jpg", ".jpeg", ".webp"):
        image = Image.open(path)
        return pytesseract.image_to_string(image)

    if suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore")

    raise ValueError(f"Unsupported syllabus file type: {suffix}")


def parse_syllabus_text(raw_text: str) -> dict:
    """
    Convert raw syllabus text into the structured hierarchy via LLM.

    Raises LLMError if the API key is missing/call fails - the router
    catches this and returns a clear 502 to the frontend rather than
    silently producing an empty plan.
    """
    if not raw_text.strip():
        raise ValueError("Extracted syllabus text is empty - check the uploaded file.")

    user_prompt = f"Syllabus text:\n\n{raw_text[:12000]}"  # cap to keep prompt reasonable
    return call_llm_json(_SYSTEM_PROMPT, user_prompt)
