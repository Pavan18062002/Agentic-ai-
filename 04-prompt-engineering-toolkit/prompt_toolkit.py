#!/usr/bin/env python3
"""
Prompt Engineering Toolkit — Assignment 04
===========================================
Compares three prompting strategies for extracting structured data from
free-text bug reports:

  1. naive_extract      — minimal one-line prompt, unstructured output
  2. structured_extract — role + explicit field/value constraints, JSON only
  3. fewshot_extract    — structured prompt + 3 worked examples

All calls use temperature=0 for deterministic, consistent extraction.
Token usage is printed per call with a running grand total.
"""

import json
import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------

load_dotenv()

_api_key = os.getenv("OPENAI_API_KEY")
if not _api_key:
    sys.exit(
        "ERROR: OPENAI_API_KEY not found in environment.\n"
        "Copy .env.example to .env and add your key."
    )

client = OpenAI(api_key=_api_key)

MODEL = "gpt-4o-mini"
TEMPERATURE = 0  # deterministic output — critical for reliable JSON extraction

# Running token counters — held in a mutable object to avoid global statements
class _TokenCounter:
    def __init__(self) -> None:
        self.prompt = 0
        self.completion = 0

    @property
    def total(self) -> int:
        return self.prompt + self.completion

    def reset(self) -> None:
        self.prompt = 0
        self.completion = 0


_tokens = _TokenCounter()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _chat(messages: list[dict]) -> tuple[str, object]:
    """Call the chat completions endpoint and return (content, usage)."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=TEMPERATURE,
    )
    return response.choices[0].message.content, response.usage


def _record_tokens(usage, label: str) -> None:
    """Add this call's usage to the running totals and print a line."""
    _tokens.prompt += usage.prompt_tokens
    _tokens.completion += usage.completion_tokens
    print(
        f"    [{label}] "
        f"prompt={usage.prompt_tokens} | "
        f"completion={usage.completion_tokens} | "
        f"running_total={_tokens.total}"
    )


def _parse_json(raw: str) -> dict:
    """
    Parse JSON from a model response, tolerating markdown code fences.

    The model sometimes wraps output in ```json ... ``` even when told not to.
    This helper strips those fences before parsing.
    """
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        inner: list[str] = []
        for line in lines[1:]:          # skip opening fence line
            if line.strip() == "```":   # stop at closing fence
                break
            inner.append(line)
        text = "\n".join(inner).strip()
    return json.loads(text)


# ---------------------------------------------------------------------------
# Strategy 1 — Naive
# ---------------------------------------------------------------------------

def naive_extract(report: str) -> str:
    """
    Minimal one-line prompt.
    Returns whatever the model produces — typically unstructured prose.
    """
    messages = [
        {
            "role": "user",
            "content": f"Extract key info from this bug report: {report}",
        }
    ]
    content, usage = _chat(messages)
    _record_tokens(usage, "naive")
    return content


# ---------------------------------------------------------------------------
# Strategy 2 — Structured
# ---------------------------------------------------------------------------

_STRUCTURED_SYSTEM = """\
You are a bug triage assistant.

Extract structured fields from the user's bug report and return ONLY a JSON \
object — no markdown, no code fences, no prose — with exactly these four fields:

  "summary"      – one concise sentence describing the bug (string)
  "component"    – the affected feature or system area (string)
  "severity"     – MUST be exactly one of: "low", "medium", "high", "critical"
  "reproducible" – true if the bug occurs consistently; false if intermittent \
(boolean)

Return ONLY the raw JSON object."""

_CORRECTIVE_MSG = (
    "Your previous response could not be parsed as valid JSON. "
    "Return ONLY a raw JSON object containing the four required fields "
    "(summary, component, severity, reproducible). "
    "No markdown, no code fences, no extra text."
)


def structured_extract(report: str) -> dict:
    """
    Structured prompt with a clear role, explicit field definitions,
    allowed severity values, and a JSON-only instruction.

    If the model returns malformed JSON, retries once with a corrective
    instruction. Never crashes — returns an error dict on repeated failure.
    """
    messages = [
        {"role": "system", "content": _STRUCTURED_SYSTEM},
        {"role": "user", "content": f"Bug report: {report}"},
    ]
    content, usage = _chat(messages)
    _record_tokens(usage, "structured")

    try:
        return _parse_json(content)
    except json.JSONDecodeError:
        print("    [structured] JSON parse failed — retrying with corrective prompt...")
        messages += [
            {"role": "assistant", "content": content},
            {"role": "user", "content": _CORRECTIVE_MSG},
        ]
        content2, usage2 = _chat(messages)
        _record_tokens(usage2, "structured-retry")
        try:
            return _parse_json(content2)
        except json.JSONDecodeError as exc:
            print(f"    [structured] Retry also failed: {exc}")
            return {"error": "parse_failure", "raw": content2}


# ---------------------------------------------------------------------------
# Strategy 3 — Few-shot
# ---------------------------------------------------------------------------

_FEWSHOT_SYSTEM = """\
You are a bug triage assistant.

Extract structured fields from the user's bug report and return ONLY a JSON \
object — no markdown, no code fences, no prose — with exactly these four fields:

  "summary"      – one concise sentence describing the bug (string)
  "component"    – the affected feature or system area (string)
  "severity"     – MUST be exactly one of: "low", "medium", "high", "critical"
  "reproducible" – true if the bug occurs consistently; false if intermittent \
(boolean)

Return ONLY the raw JSON object.

--- EXAMPLES ---

Bug report: "The app crashes every time I tap Save on the profile settings \
page on iPhone."
Output: {"summary": "App crashes on Save in profile settings on iOS", \
"component": "Profile Settings", "severity": "critical", "reproducible": true}

Bug report: "Sometimes the dashboard takes forever to load, maybe once a week."
Output: {"summary": "Dashboard intermittently has very slow load times", \
"component": "Dashboard", "severity": "medium", "reproducible": false}

Bug report: "There is a small typo on the About page — \
'Welocome' instead of 'Welcome'."
Output: {"summary": "Typo on the About page copy", \
"component": "About Page", "severity": "low", "reproducible": true}

--- END EXAMPLES ---"""


def fewshot_extract(report: str) -> dict:
    """
    Few-shot prompt: the structured system message augmented with three
    complete input→output examples so the model can pattern-match the
    exact expected format.

    Same JSON-robustness guarantee as structured_extract.
    """
    messages = [
        {"role": "system", "content": _FEWSHOT_SYSTEM},
        {"role": "user", "content": f"Bug report: {report}"},
    ]
    content, usage = _chat(messages)
    _record_tokens(usage, "fewshot")

    try:
        return _parse_json(content)
    except json.JSONDecodeError:
        print("    [fewshot] JSON parse failed — retrying with corrective prompt...")
        messages += [
            {"role": "assistant", "content": content},
            {"role": "user", "content": _CORRECTIVE_MSG},
        ]
        content2, usage2 = _chat(messages)
        _record_tokens(usage2, "fewshot-retry")
        try:
            return _parse_json(content2)
        except json.JSONDecodeError as exc:
            print(f"    [fewshot] Retry also failed: {exc}")
            return {"error": "parse_failure", "raw": content2}


# ---------------------------------------------------------------------------
# Validation helper
# ---------------------------------------------------------------------------

_REQUIRED_KEYS = {"summary", "component", "severity", "reproducible"}
_VALID_SEVERITIES = {"low", "medium", "high", "critical"}


def _is_valid(result: dict) -> bool:
    """Return True if result is a properly structured extraction."""
    if not isinstance(result, dict):
        return False
    if "error" in result:
        return False
    if not _REQUIRED_KEYS.issubset(result.keys()):
        return False
    if result.get("severity") not in _VALID_SEVERITIES:
        return False
    if not isinstance(result.get("reproducible"), bool):
        return False
    return True


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------

def main() -> None:
    # Reset totals (useful if main() is called multiple times in tests)
    _tokens.reset()

    # Load reports
    reports_path = os.path.join(os.path.dirname(__file__), "reports.json")
    with open(reports_path, "r", encoding="utf-8") as fh:
        reports: list[str] = json.load(fh)

    print(f"Loaded {len(reports)} bug reports.")
    print(f"Model: {MODEL}  |  Temperature: {TEMPERATURE}")
    print("=" * 72)

    all_results: list[dict] = []

    for idx, report in enumerate(reports, start=1):
        preview = report[:90] + ("..." if len(report) > 90 else "")
        print(f"\n{'─' * 72}")
        print(f"REPORT {idx}: {preview}")
        print(f"{'─' * 72}")

        # ── Strategy 1: Naive ──────────────────────────────────────────────
        print("  ▶ NAIVE")
        naive_result = naive_extract(report)
        naive_preview = naive_result[:140].replace("\n", " ")
        print(f"    Output: {naive_preview}{'...' if len(naive_result) > 140 else ''}")

        # ── Strategy 2: Structured ─────────────────────────────────────────
        print("  ▶ STRUCTURED")
        structured_result = structured_extract(report)
        print(f"    Output: {json.dumps(structured_result)}")
        print(f"    Valid:  {_is_valid(structured_result)}")

        # ── Strategy 3: Few-shot ───────────────────────────────────────────
        print("  ▶ FEW-SHOT")
        fewshot_result = fewshot_extract(report)
        print(f"    Output: {json.dumps(fewshot_result)}")
        print(f"    Valid:  {_is_valid(fewshot_result)}")

        all_results.append(
            {
                "report": report,
                "naive": naive_result,
                "structured": structured_result,
                "fewshot": fewshot_result,
            }
        )

    # ── Token summary ──────────────────────────────────────────────────────
    print(f"\n{'=' * 72}")
    print("TOKEN SUMMARY")
    print(f"  Total prompt tokens     : {_tokens.prompt}")
    print(f"  Total completion tokens : {_tokens.completion}")
    print(f"  Grand total             : {_tokens.total}")

    # ── Reliability summary ────────────────────────────────────────────────
    n = len(reports)
    structured_valid = sum(1 for r in all_results if _is_valid(r["structured"]))
    fewshot_valid    = sum(1 for r in all_results if _is_valid(r["fewshot"]))

    print(f"\n{'─' * 72}")
    print("RELIABILITY SUMMARY")
    print(f"  structured_extract : {structured_valid}/{n} valid structured outputs")
    print(f"  fewshot_extract    : {fewshot_valid}/{n} valid structured outputs")
    print(f"  naive_extract      : 0/{n} (unstructured by design)")
    print(f"{'=' * 72}\n")


if __name__ == "__main__":
    main()
