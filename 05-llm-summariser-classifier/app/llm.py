import json

import openai

from app.config import settings

# ---------------------------------------------------------------------------
# Prompt templates
# ---------------------------------------------------------------------------

_SUMMARISE_SYSTEM = (
    "You are a precise text summariser. "
    "Always respond with valid JSON only — no markdown fences, no extra text."
)

_SUMMARISE_USER = """\
Summarise the following text in at most 3 sentences.
Return ONLY valid JSON with exactly these two fields:
{{
  "summary": "<your summary, 3 sentences maximum>",
  "word_count": <integer: number of words in your summary>
}}

Text to summarise:
{text}"""

_CLASSIFY_SYSTEM = (
    "You are a precise text classifier. "
    "Always respond with valid JSON only — no markdown fences, no extra text."
)

_CLASSIFY_USER = """\
Classify the following text into exactly one of these four categories:
  bug, feature, question, feedback

Return ONLY valid JSON with exactly these three fields:
{{
  "category": "<exactly one of: bug, feature, question, feedback>",
  "confidence": <float between 0.0 and 1.0>,
  "rationale": "<one sentence explaining your classification>"
}}

Text to classify:
{text}"""

_CORRECTIVE_USER = """\
Your previous response was not valid JSON. \
Respond with ONLY valid JSON matching this format exactly:
{expected_format}"""


# ---------------------------------------------------------------------------
# Internal LLM caller
# ---------------------------------------------------------------------------

def _call_llm(messages: list[dict]) -> str:
    client = openai.OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.llm_model,
        messages=messages,
    )
    return response.choices[0].message.content


# ---------------------------------------------------------------------------
# Public helpers — each raises json.JSONDecodeError on persistent failure
# ---------------------------------------------------------------------------

def get_summarise_response(text: str) -> dict:
    """Call LLM for summarisation.  Retries once on invalid JSON."""
    messages = [
        {"role": "system", "content": _SUMMARISE_SYSTEM},
        {"role": "user", "content": _SUMMARISE_USER.format(text=text)},
    ]
    raw = _call_llm(messages)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        messages.extend([
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": _CORRECTIVE_USER.format(
                    expected_format='{"summary": "...", "word_count": 42}'
                ),
            },
        ])
        raw2 = _call_llm(messages)
        return json.loads(raw2)  # propagates JSONDecodeError on 2nd failure


def get_classify_response(text: str) -> dict:
    """Call LLM for classification.  Retries once on invalid JSON."""
    messages = [
        {"role": "system", "content": _CLASSIFY_SYSTEM},
        {"role": "user", "content": _CLASSIFY_USER.format(text=text)},
    ]
    raw = _call_llm(messages)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        messages.extend([
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": _CORRECTIVE_USER.format(
                    expected_format=(
                        '{"category": "bug", "confidence": 0.95, "rationale": "..."}'
                    )
                ),
            },
        ])
        raw2 = _call_llm(messages)
        return json.loads(raw2)
