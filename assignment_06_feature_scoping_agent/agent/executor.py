import os
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState

# ── Prompt Templates ──────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a senior software engineer executing a project plan step.
Your job is to simulate the execution of a single implementation step.

You MUST respond with ONLY a valid JSON object. No extra text before or after.

The JSON object must have exactly these 3 fields:
{
  "technical_approach": "2-3 sentences describing how this step is implemented technically",
  "dependencies": "list any dependencies on prior steps or external systems (e.g. 'Depends on Step 1 schema design; requires Stripe API access'). Write 'None' if no dependencies.",
  "effort_estimate": "small" or "medium" or "large"
}

Effort estimate scale:
  small  = less than 4 hours
  medium = 4 to 8 hours
  large  = more than 8 hours

Rules:
- Be specific and practical in technical_approach
- Reference prior steps by name when listing dependencies
- No markdown, no code fences, just the raw JSON object
"""

USER_PROMPT_TEMPLATE = """Feature Request:
{request}

Current Step to Execute:
Step Name: {step_name}
Description: {description}
Expected Output: {expected_output}
Acceptance Criteria: {acceptance_criteria}
Step Number: {step_number} of {total_steps}

Simulate the execution of this step and return a JSON result."""


# ── Helper: Execute One Step with Retry ───────────────────────────────────────

def _execute_step_with_retry(
    request: str,
    step: dict,
    step_number: int,
    total_steps: int,
    max_retries: int = 3,
) -> dict:
    """
    Calls OpenAI to simulate execution of a single plan step.
    Retries up to max_retries times if JSON parsing fails.
    """
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0.2,  # spec requires 0.2
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=USER_PROMPT_TEMPLATE.format(
            request=request,
            step_name=step["step_name"],
            description=step["description"],
            expected_output=step["expected_output"],
            acceptance_criteria=step["acceptance_criteria"],
            step_number=step_number,
            total_steps=total_steps,
        )),
    ]

    last_error = None
    valid_efforts = {"small", "medium", "large"}

    for attempt in range(1, max_retries + 1):
        print(f"    [Executor] Step {step_number} — Attempt {attempt}/{max_retries}...")

        try:
            response = llm.invoke(messages)
            raw = response.content.strip()

            # Strip accidental markdown code fences if present
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
                raw = raw.strip()

            result = json.loads(raw)

            # Validate structure
            if not isinstance(result, dict):
                raise ValueError("Response is not a JSON object")

            required_keys = {"technical_approach", "dependencies", "effort_estimate"}
            missing = required_keys - set(result.keys())
            if missing:
                raise ValueError(f"Result missing keys: {missing}")

            if result["effort_estimate"] not in valid_efforts:
                raise ValueError(
                    f"Invalid effort_estimate '{result['effort_estimate']}'. "
                    f"Must be one of: {valid_efforts}"
                )

            print(f"    [Executor] ✅ Step {step_number} — COMPLETED")
            return result

        except (json.JSONDecodeError, ValueError) as e:
            last_error = e
            print(f"    [Executor] ⚠️  Attempt {attempt} failed: {e}")

    raise RuntimeError(
        f"Executor failed on step {step_number} after {max_retries} attempts. "
        f"Last error: {last_error}"
    )


# ── Node Function ──────────────────────────────────────────────────────────────

def executor_node(state: AgentState) -> dict:
    """
    LangGraph node function for the Executor.
    Processes ONE step per call — LangGraph loops it back via routing.

    Reads:  state["plan"], state["current_step_idx"], state["request"]
    Writes: state["execution_log"] (one new entry), state["current_step_idx"]
    """
    idx = state["current_step_idx"]
    step = state["plan"][idx]
    step_number = idx + 1
    total_steps = len(state["plan"])

    print(f"\n[Executor] Processing step {step_number}/{total_steps}: {step['step_name']}")

    result = _execute_step_with_retry(
        request=state["request"],
        step=step,
        step_number=step_number,
        total_steps=total_steps,
    )

    # ── Log entry matches spec: "Step {n}/{total}: {result}" ──────────────────
    log_entry = (
        f"Step {step_number}/{total_steps}: {step['step_name']} | "
        f"Technical Approach: {result['technical_approach']} | "
        f"Dependencies: {result['dependencies']} | "
        f"Effort Estimate: {result['effort_estimate'].upper()}"
    )

    print(f"[Executor] Step {step_number} logged. Moving to step {step_number + 1}.")

    return {
        "execution_log": [log_entry],
        "current_step_idx": idx + 1,
    }
