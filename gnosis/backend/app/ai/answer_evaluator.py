"""
Answer Evaluator.

Responsibility: grade a student's answer semantically against a rubric
(list of key points), not via exact string match. This is the module
that realizes the "F = ma vs a full sentence" example from the project
spec - it must recognize conceptual equivalence, not literal equivalence.

Explicitly confidence-aware: if OCR confidence is low, the prompt tells
the LLM to grade leniently on wording/notation issues and focus only on
whether the *concept* is identifiable, and the router surfaces low
confidence to the user so they know a low score might be an OCR artifact
rather than a genuine misunderstanding.
"""
from app.ai.llm_client import call_llm_json

_SYSTEM_PROMPT = """You are grading a student's handwritten exam answer that has been
extracted via OCR. The OCR text may contain errors, especially for mathematical
notation, symbols, and handwriting artifacts - do not penalize the student for
apparent OCR garbling if the underlying concept is still identifiable.

You are given:
- the question
- a rubric: a list of key points a complete answer should contain
- the OCR-extracted student answer text
- an OCR confidence score (0-1); if this is low, be more lenient about exact
  wording/symbols and focus on whether the concept is present at all

Grade holistically:
1. Concept correctness
2. Presence of each rubric key point (semantic match, not exact wording)
3. Formula/equation correctness where relevant
4. Logical/step validity for numerical or derivation answers

Return ONLY valid JSON (no markdown fences, no commentary) matching:
{
  "score": 7.5,
  "max_score": 10,
  "feedback": "one to three sentences of constructive feedback",
  "missed_points": ["rubric point(s) not addressed"],
  "matched_points": ["rubric point(s) addressed"]
}
"""


def evaluate_answer(
    question_text: str,
    rubric: list[str],
    ocr_text: str,
    ocr_confidence: float,
) -> dict:
    """Grade an OCR-extracted answer against a question's rubric."""
    user_prompt = (
        f"Question: {question_text}\n\n"
        f"Rubric key points: {rubric}\n\n"
        f"OCR-extracted student answer: {ocr_text}\n\n"
        f"OCR confidence: {ocr_confidence}"
    )
    return call_llm_json(_SYSTEM_PROMPT, user_prompt)
