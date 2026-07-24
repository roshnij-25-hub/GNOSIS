"""
Question Bank Ingester.

Responsibility: take a student-supplied "important questions" file (their
own question bank - handwritten/printed photo, PDF, or typed text) and:
  1. Split it into individual questions.
  2. Match each question to the single best-fit topic from this subject's
     already-parsed syllabus hierarchy.
  3. Generate a grading rubric for each question (the user's question bank
     rarely comes with model answers, so a rubric still has to be derived
     from the question + topic context, the same way question_generator
     does for AI-authored questions).

Kept as its own file (not merged into question_generator.py) because the
input here is unstructured, user-authored text needing segmentation and
topic-matching - a materially different job from generating a fresh
question from a known topic.
"""
from app.ai.llm_client import call_llm_json

_SYSTEM_PROMPT = """You are processing a student's own "important questions" list for exam prep.
You are given:
- a list of topics for this subject, each with an id and name
- raw text extracted from the student's question bank (may be messy OCR output,
  numbered questions, or a mix of formatting)

Your job:
1. Split the raw text into distinct individual questions (ignore headers, page numbers,
   instructions, or anything that isn't actually a question).
2. For each question, pick the SINGLE best-matching topic_id from the provided list.
   Always use an id from the given list - never invent one.
3. For each question, produce a grading rubric: 3-6 short key points a complete,
   correct answer must contain, phrased as checkable facts/steps.

Return ONLY valid JSON (no markdown fences, no commentary) as a list:
[
  {
    "question_text": "string",
    "topic_id": 12,
    "rubric": ["key point 1", "key point 2"]
  }
]

If the raw text contains no identifiable questions, return an empty list: []
"""


def ingest_question_bank(raw_text: str, topics: list[dict]) -> list[dict]:
    """
    Args:
        raw_text: extracted text from the uploaded question bank file.
        topics: list of {"id": int, "name": str} for this subject's topics/subtopics
                (only leaf-ish levels should be passed in - the caller decides which).

    Returns:
        list of {"question_text": str, "topic_id": int, "rubric": list[str]},
        already filtered to only include topic_ids that were actually offered.
    """
    if not raw_text.strip() or not topics:
        return []

    topic_list_str = "\n".join(f"- id={t['id']}: {t['name']}" for t in topics)
    user_prompt = (
        f"Topics:\n{topic_list_str}\n\n"
        f"Raw question bank text:\n\n{raw_text[:12000]}"
    )
    result = call_llm_json(_SYSTEM_PROMPT, user_prompt)
    if isinstance(result, dict):
        result = [result]

    valid_ids = {t["id"] for t in topics}
    return [item for item in result if item.get("topic_id") in valid_ids]
