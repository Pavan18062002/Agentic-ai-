
import os
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState

# ── Prompt Templates ──────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a senior software engineering reviewer.
Your job is to review a feature scoping execution log against a fixed rubric.

You MUST respond with ONLY a valid JSON object. No extra text before or after.

The JSON object must have exactly these 3 fields:
{
  "coverage_score": <integer from 1 to 5>,
  "gaps": ["gap description", ...],
  "recommendation": "Approved for development" or "Needs revision: <specific reason>"
}

Scoring Rubric — award one point for each of the following 5 criteria:
  1. The plan includes a requirements or specification step
  2. The plan includes a design or architecture step
  3. The plan includes implementation/development steps
  4. The plan explicitly includes error handling and/or failure recovery
  5. The plan explicitly includes a rollback strategy and/or testing strategy

Rules:
- Score ONLY against the 5 rubric criteria above — do not invent new criteria
- A gap is ONLY a rubric criterion that is completely absent from the plan
- If all 5 criteria are present, gaps must be an empty list []
- If coverage_score is 5, recommendation MUST be "Approved for development"
- If coverage_score is 4 or below, recommendation MUST start with "Needs revision: "
  and name only the missing rubric criteria
- Do not penalise for missing documentation, security, user guides, or anything
  not listed in the 5 rubric criteria above
- No markdown, no code fences, just the raw JSON object
"""

USER_PROMPT_TEMPLATE = """Feature Request:
{request}

Execution Log ({step_count} steps completed):
{execution_log}

Review the execution log against the 5-point rubric and return a JSON object
with coverage_score, gaps, and recommendation."""


# ── Helper: Call OpenAI with Retry ────────────────────────────────────────────

def _call_openai_with_retry(request: str, execution_log: list, max_retries: int = 3) -> dict:
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0.2,
    )

    # Format execution log for the prompt
    log_text = ""
    for entry in execution_log:
        if isinstance(entry, dict):
            log_text += f"\nStep {entry['step_number']}/{entry['total_steps']}: {entry['label']}\n"
            log_text += f"  Technical Approach : {entry['technical_approach']}\n"
            log_text += f"  Dependencies       : {entry['dependencies']}\n"
            log_text += f"  Effort Estimate    : {entry['effort_estimate']}\n"
        else:
            log_text += f"\n{entry}\n"

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=USER_PROMPT_TEMPLATE.format(
            request=request,
            step_count=len(execution_log),
            execution_log=log_text,
        )),
    ]

    last_error = None
    last_raw = ""

    for attempt in range(1, max_retries + 1):
        print(f"  [Reviewer] Attempt {attempt}/{max_retries} — calling OpenAI...")

        if attempt > 1 and last_error is not None:
            correction = f"""Your previous response could not be parsed as valid JSON.

Error: {last_error}

Previous response:
{last_raw}

Return ONLY a valid JSON object with exactly these 3 fields:
coverage_score (int 1-5), gaps (list of strings), recommendation (string).
No markdown, no code fences."""
            messages.append(HumanMessage(content=correction))

        try:
            response = llm.invoke(messages)
            last_raw = response.content.strip()
            raw = last_raw

            # Strip accidental markdown fences
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
                raw = raw.strip()

            review = json.loads(raw)

            # Validate structure
            required_keys = {"coverage_score", "gaps", "recommendation"}
            missing = required_keys - set(review.keys())
            if missing:
                raise ValueError(f"Missing keys: {missing}")

            score = review["coverage_score"]
            if not isinstance(score, int) or not (1 <= score <= 5):
                raise ValueError(f"coverage_score must be int 1-5, got: {score}")

            if not isinstance(review["gaps"], list):
                raise ValueError("gaps must be a list")

            if not isinstance(review["recommendation"], str):
                raise ValueError("recommendation must be a string")

            # Print summary
            rec_short = review["recommendation"][:80]
            print(f"  [Reviewer] ✅ Review complete — Score: {score}/5 | {rec_short}")
            print(f"[Reviewer] Coverage Score : {score}/5")
            print(f"[Reviewer] Gaps Found     : {len(review['gaps'])}")
            print(f"[Reviewer] Recommendation : {review['recommendation']}")

            return review

        except (json.JSONDecodeError, ValueError) as e:
            last_error = e
            print(f"  [Reviewer] ⚠️  Attempt {attempt} failed: {e}")

    raise RuntimeError(
        f"Reviewer failed after {max_retries} attempts. Last error: {last_error}"
    )


# ── Node Function ─────────────────────────────────────────────────────────────

def reviewer_node(state: AgentState) -> dict:
    """
    LangGraph node function for the Reviewer.
    Reads:  state["request"], state["execution_log"]
    Writes: state["review"]
    """
    print("\n[Reviewer] Starting final review...")
    print(f"[Reviewer] Reviewing {len(state['execution_log'])} completed steps...")

    review = _call_openai_with_retry(
        request=state["request"],
        execution_log=state["execution_log"],
    )

    return {"review": review}
