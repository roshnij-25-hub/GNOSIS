"""
Thin wrapper around the Groq API.

Groq's API is OpenAI-SDK-compatible, so this uses the `openai` package
pointed at Groq's base URL rather than a Groq-specific SDK. Every AI module
(syllabus_parser, question_generator, answer_evaluator) calls through this
single function instead of constructing requests directly - keeps the API
key, model name, and error handling in one place, and means switching
providers again later only requires editing this one file.
"""
import json
import re

from openai import OpenAI

from app.core.config import GROQ_API_KEY, GROQ_BASE_URL, LLM_MODEL, LLM_MAX_TOKENS

_client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL) if GROQ_API_KEY else None


class LLMError(Exception):
    """Raised when the LLM call fails or returns unparsable output."""


def call_llm(system_prompt: str, user_prompt: str, max_tokens: int = LLM_MAX_TOKENS) -> str:
    """
    Send a single-turn prompt to Groq and return the raw text response.

    Raises LLMError if the API key is missing or the call fails, so callers
    can decide how to degrade (e.g. fall back to a simpler heuristic).
    """
    if _client is None:
        raise LLMError(
            "GROQ_API_KEY is not set. Export it before starting the server: "
            "export GROQ_API_KEY=gsk_..."
        )
    try:
        response = _client.chat.completions.create(
            model=LLM_MODEL,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""
    except Exception as exc:  # noqa: BLE001 - surface as domain-specific error
        raise LLMError(f"LLM call failed: {exc}") from exc


def call_llm_json(system_prompt: str, user_prompt: str, max_tokens: int = LLM_MAX_TOKENS) -> dict | list:
    """
    Call the LLM and parse the response as JSON.

    The system prompt passed in MUST instruct the model to return ONLY
    JSON (no markdown fences, no preamble). This function additionally
    strips code fences defensively in case the model adds them anyway.
    """
    raw = call_llm(system_prompt, user_prompt, max_tokens)
    cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMError(f"LLM did not return valid JSON: {exc}\nRaw output: {raw[:500]}") from exc
