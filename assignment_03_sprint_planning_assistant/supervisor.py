
"""
M3 - Supervisor Node
======================
The central LLM router. Uses Pydantic structured output to guarantee
valid worker names.

Key fixes:
  1. worker_done flag stops infinite routing loops.
  2. Keyword check before LLM call catches FINISH phrases reliably.
  3. Only latest message sent to LLM — prevents history confusing router.
"""

import os

from dotenv import load_dotenv
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

load_dotenv()


# ── Routing schema ────────────────────────────────────────────────────────────
class RoutingDecision(BaseModel):
    """
    Structured output from the supervisor LLM.
    Pydantic enforces that next must be one of the 4 valid strings.
    """

    next: str = Field(
        description=(
            "The worker node to invoke next. "
            "Must be EXACTLY one of: "
            "sprint_builder | capacity_checker | risk_assessor | FINISH"
        )
    )
    reasoning: str = Field(
        description="One sentence explaining why this routing decision was made."
    )


# ── Supervisor LLM with structured output ────────────────────────────────────
_supervisor_llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    temperature=0,
).with_structured_output(RoutingDecision)

_SYSTEM_PROMPT = """You are the Supervisor of a Sprint Planning Assistant.
Your SOLE job is to read the latest user message and route it to the correct specialist.

ROUTING TABLE (apply rules in order, first match wins):
┌─────────────────────────────────────────────────────┬──────────────────┐
│ User says...                                        │ Route to...      │
├─────────────────────────────────────────────────────┼──────────────────┤
│ "Plan..." / "Add tasks for..." / "Break down..."    │ sprint_builder   │
│ "Create tasks" / "Decompose feature"                │ sprint_builder   │
├─────────────────────────────────────────────────────┼──────────────────┤
│ "Check capacity" / "How many SP" / "Are we over"    │ capacity_checker │
│ "Velocity" / "story points" / "over budget"         │ capacity_checker │
│ "capacity" / "bandwidth"                            │ capacity_checker │
├─────────────────────────────────────────────────────┼──────────────────┤
│ "Any risks" / "What could go wrong" / "Blockers"    │ risk_assessor    │
│ "Concerns" / "risk" / "danger" / "issues"           │ risk_assessor    │
├─────────────────────────────────────────────────────┼──────────────────┤
│ "Done" / "That's all" / "Nothing else"              │ FINISH           │
│ "Quit" / "Exit" / "Bye" / "Stop"                   │ FINISH           │
└─────────────────────────────────────────────────────┴──────────────────┘

RULES:
- Never invent a worker name not in the table above.
- If ambiguous, pick the closest match.
- Route to FINISH only when user explicitly ends the session.
- Focus ONLY on the single message provided. Ignore any prior context.
"""

# ── FINISH keywords — checked before LLM call ────────────────────────────────
_FINISH_KEYWORDS = (
    "done",
    "that's all",
    "thats all",
    "nothing else",
    "quit",
    "exit",
    "bye",
    "stop",
    "finish",
    "end",
    "no more",
    "all done",
)


# ── Supervisor node ───────────────────────────────────────────────────────────
async def supervisor_node(state: dict) -> dict:
    """
    M3 Supervisor Node
    -------------------
    Order of checks:
      1. No messages         → FINISH
      2. worker_done = True  → FINISH (worker just completed)
      3. Keyword match       → FINISH (catches Done, Quit etc.)
      4. LLM router          → correct worker
                               NOTE: only sends latest message to LLM
                               so conversation history never confuses router
    """
    messages = state.get("messages", [])

    # ── Check 1: no messages ──────────────────────────────────────────────
    if not messages:
        print("[Supervisor] No messages — routing to FINISH")
        return {**state, "next_worker": "FINISH", "worker_done": False}

    # ── Check 2: worker just finished ────────────────────────────────────
    if state.get("worker_done", False):
        print("[Supervisor] Worker completed — routing to FINISH")
        return {**state, "next_worker": "FINISH", "worker_done": False}

    # ── Check 3: keyword match BEFORE LLM call ────────────────────────────
    latest_content = messages[-1].content.strip().lower()
    if any(keyword in latest_content for keyword in _FINISH_KEYWORDS):
        print(f"[Supervisor] Keyword match → FINISH")
        return {**state, "next_worker": "FINISH", "worker_done": False}

    # ── Check 4: LLM router — ONLY latest message sent ───────────────────
    # Sending full history caused the LLM to misroute based on
    # previous messages. Sending only the latest message fixes this.
    print(f"\n{'=' * 55}")
    print(f"[Supervisor] Evaluating: '{messages[-1].content}'")

    decision: RoutingDecision = await _supervisor_llm.ainvoke(
        [SystemMessage(content=_SYSTEM_PROMPT), messages[-1]]
    )

    print(f"[Supervisor] → {decision.next}")
    print(f"[Supervisor] Reason: {decision.reasoning}")
    print(f"{'=' * 55}")

    return {
        **state,
        "next_worker": decision.next,
        "worker_done": False,
    }


# ── Conditional edge function ─────────────────────────────────────────────────
def route_after_supervisor(state: dict) -> str:
    """
    Reads state["next_worker"] and returns the node name.
    Called by add_conditional_edges in graph.py.
    """
    destination = state.get("next_worker", "FINISH")
    print(f"[Router] Directing to: {destination}")
    return destination
