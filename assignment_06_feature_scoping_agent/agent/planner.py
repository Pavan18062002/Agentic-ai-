import os
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState

# ── Prompt Templates ──────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a senior software product manager.
Your job is to break down a feature request into a clear, structured plan.

You MUST respond with ONLY a valid JSON array. No extra text before or after.

Each item in the array must have exactly these 4 fields:
{
  "step_name": "short name for this step",
  "description": "what needs to be done in this step",
  "expected_output": "specific deliverable produced at the end of this step (e.g. 'An entity-relationship diagram for the notifications schema')",
  "acceptance_criteria": "how we know this step is complete and correct (e.g. 'Diagram reviewed and approved by TechLead')"
}

Rules:
- Return between 4 and 6 steps
- Steps must be in logical order
- Be specific and practical
- Your plan MUST include a step that covers error handling and failure recovery
  (e.g. retry logic, fallback behaviour, alerting on failure, graceful degradation)
- Your plan MUST include a step or explicit sub-task that covers rollback strategy
  (e.g. DB migration rollback script, deployment rollback via feature flag, blue-green cutover)
- No markdown, no code fences, just the raw JSON array
"""

USER_PROMPT_TEMPLATE = """Feature Request:
{request}

Break this down into 4-6 implementation steps as a JSON array.

Important: your plan must explicitly include steps for error handling/failure recovery
and rollback strategy. These are mandatory — do not omit them."""

CORRECTION_PROMPT_TEMPLATE = """Your previous response could not be parsed as valid JSON.

Error: {error}

Previous response:
{previous_response}

You MUST return ONLY a valid JSON array of 4-6 steps. Each step must have exactly
these 4 fields: step_name, description, expected_output, acceptance_criteria.
Remember: the plan must include error handling and rollback steps.
No markdown, no code fences, no extra text — just the raw JSON array."""


# ── Helper: Call OpenAI with Correction-Prompt Retry ─────────────────────────

def _call_openai_with_retry(request: str, max_retries: int = 3) -> list:
    """
    Calls OpenAI and parses the JSON plan.
    On first parse error, retries with a correction prompt.
    """
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0.7,
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=USER_PROMPT_TEMPLATE.format(request=request)),
    ]

    last_error = None
    last_raw = ""

    for attempt in range(1, max_retries + 1):
        print(f"  [Planner] Attempt {attempt}/{max_retries} — calling OpenAI...")

        # From attempt 2 onward, append a correction prompt
        if attempt > 1 and last_error is not None:
            correction = CORRECTION_PROMPT_TEMPLATE.format(
                error=str(last_error),
                previous_response=last_raw,
            )
            messages = [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=USER_PROMPT_TEMPLATE.format(request=request)),
                HumanMessage(content=correction),
            ]
            print(f"  [Planner] Sending correction prompt for attempt {attempt}...")

        try:
            response = llm.invoke(messages)
            last_raw = response.content.strip()
            raw = last_raw

            # Strip accidental markdown code fences if present
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
                raw = raw.strip()

            plan = json.loads(raw)

            # Validate structure
            if not isinstance(plan, list):
                raise ValueError("Response is not a JSON array")
            if not (4 <= len(plan) <= 6):
                raise ValueError(f"Expected 4-6 steps, got {len(plan)}")

            required_keys = {"step_name", "description", "expected_output", "acceptance_criteria"}
            for i, step in enumerate(plan):
                missing = required_keys - set(step.keys())
                if missing:
                    raise ValueError(f"Step {i+1} missing keys: {missing}")

            print(f"  [Planner] ✅ Plan generated with {len(plan)} steps")
            return plan

        except (json.JSONDecodeError, ValueError) as e:
            last_error = e
            print(f"  [Planner] ⚠️  Attempt {attempt} failed: {e}")

    raise RuntimeError(
        f"Planner failed after {max_retries} attempts. Last error: {last_error}"
    )


# ── Node Function ──────────────────────────────────────────────────────────────

def planner_node(state: AgentState) -> dict:
    """
    LangGraph node function for the Planner.
    Reads:  state["request"]
    Writes: state["plan"], state["current_step_idx"]
    """
    print("\n[Planner] Starting plan generation...")
    print(f"[Planner] Request: {state['request'][:80]}...")

    plan = _call_openai_with_retry(state["request"])

    print("[Planner] Plan steps:")
    for i, step in enumerate(plan, 1):
        print(f"  {i}. {step['step_name']}")

    return {
        "plan": plan,
        "current_step_idx": 0,
    }
