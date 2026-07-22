"""
Assignment 01 — Developer Assist Agent
Pattern : ReAct (Thought → Action → Observation loop)
Stack   : Python · LangGraph · OpenAI · 3 tools
"""

import re
import operator
from pathlib import Path
from typing import TypedDict, Optional, Annotated

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END

# Walk up from this file's location to find .env (covers running from any subfolder)
_env_path = Path(__file__).resolve().parent
while _env_path != _env_path.parent:
    if (_env_path / ".env").exists():
        load_dotenv(_env_path / ".env")
        break
    _env_path = _env_path.parent

# ── LLM instance (shared) ─────────────────────────────────────────────────────
_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


# ═══════════════════════════════════════════════════════════════════════════════
# STATE SCHEMA  (M1)
# ═══════════════════════════════════════════════════════════════════════════════
class AgentState(TypedDict):
    query: str                                   # original user question
    thoughts: Annotated[list[str], operator.add]      # accumulated Thoughts
    actions: Annotated[list[str], operator.add]       # tool names chosen
    action_inputs: Annotated[list[str], operator.add] # inputs passed to tools
    observations: Annotated[list[str], operator.add]  # tool return values
    final_answer: Optional[str]                  # set when reasoning is done
    iteration_count: int                         # tracks loop depth
    max_iterations: int                          # configurable safety limit (default 6)


# ═══════════════════════════════════════════════════════════════════════════════
# TOOLS  (M2)
# ═══════════════════════════════════════════════════════════════════════════════
def story_estimator(description: str) -> str:
    """Return a Fibonacci story-point estimate + 2-sentence rationale."""
    prompt = (
        "You are a senior engineer estimating story points using Fibonacci scale.\n"
        f'Feature: "{description}"\n\n'
        "Reply with ONLY this format (no extra text):\n"
        '"<N> points — <sentence about complexity>; <sentence about infrastructure/risk>."\n'
        "N must be one of: 1, 2, 3, 5, 8, 13."
    )
    return _llm.invoke([HumanMessage(content=prompt)]).content.strip()


def tech_stack_advisor(requirements: str) -> str:
    """Return 2-3 framework/tool recommendations with one-sentence reasons."""
    prompt = (
        "You are a senior solutions architect recommending a tech stack.\n"
        f'Requirements: "{requirements}"\n\n'
        "Reply with ONLY 2-3 lines, one tool per line, this format:\n"
        "ToolName — one-sentence reason why it fits.\n"
        "No preamble, no numbering, no extra text."
    )
    return _llm.invoke([HumanMessage(content=prompt)]).content.strip()


def doc_summariser(text: str) -> str:
    """Summarise any technical documentation into exactly 3 bullet points."""
    prompt = (
        "You are a technical writer. Summarise the documentation below into "
        "EXACTLY 3 bullet points. Each bullet must be one sentence.\n"
        "Format:\n• sentence\n• sentence\n• sentence\n\n"
        f"Documentation:\n{text}"
    )
    return _llm.invoke([HumanMessage(content=prompt)]).content.strip()


# Tool registry used by the dispatcher
TOOLS: dict = {
    "story_estimator": story_estimator,
    "tech_stack_advisor": tech_stack_advisor,
    "doc_summariser": doc_summariser,
}

# ── ReAct system prompt ───────────────────────────────────────────────────────
_REACT_SYSTEM = """\
You are a developer assistant that reasons step-by-step using the ReAct framework.

Available tools:
1. story_estimator(description)  — Estimates story points for a feature description.
   Use when asked about effort, estimation, or story points.
2. tech_stack_advisor(requirements) — Recommends 2-3 frameworks/tools.
   Use when asked about tech stack, frameworks, or what technology to choose.
3. doc_summariser(text) — Summarises documentation into 3 bullet points.
   Use when asked to summarise or explain a document.

STRICT OUTPUT FORMAT — use EXACTLY one of these two formats per turn:

Format A  (when you need a tool):
Thought: <your reasoning about what to do next>
Action: <tool_name>
Action Input: <exact input string for the tool>

Format B  (when you have enough information):
Thought: <your final synthesis reasoning>
Final Answer: <complete answer referencing all tool observations>

Rules:
- Always start with Thought.
- Call exactly ONE tool per turn.
- Only write Final Answer when you have all required information.
- Do NOT add any text outside the format above.
"""


# ═══════════════════════════════════════════════════════════════════════════════
# GRAPH NODES  (M3)
# ═══════════════════════════════════════════════════════════════════════════════
def llm_node(state: AgentState) -> dict:
    """LLM reasoning node — produces Thought + Action OR Final Answer."""

    # Build conversation history for the LLM
    context = f"User Query: {state['query']}\n\n"
    for thought, action, action_input, obs in zip(
        state["thoughts"],
        state["actions"],
        state["action_inputs"],
        state["observations"],
    ):
        context += (
            f"Thought: {thought}\n"
            f"Action: {action}\n"
            f"Action Input: {action_input}\n"
            f"Observation: {obs}\n\n"
        )

    messages = [
        SystemMessage(content=_REACT_SYSTEM),
        HumanMessage(content=context + "What is your next step?"),
    ]

    raw = _llm.invoke(messages).content.strip()

    # ── Parse structured output ───────────────────────────────────────────────
    thought_m = re.search(
        r"Thought:\s*(.+?)(?=\nAction:|\nFinal Answer:|$)", raw, re.DOTALL
    )
    action_m = re.search(
        r"Action:\s*(.+?)(?=\nAction Input:|$)", raw, re.DOTALL
    )
    input_m = re.search(
        r"Action Input:\s*(.+?)(?=\nThought:|$)", raw, re.DOTALL
    )
    final_m = re.search(r"Final Answer:\s*(.+)", raw, re.DOTALL)

    if thought_m:
        thought = thought_m.group(1).strip()
    else:
        # LLM deviated from the strict format — use first non-empty line to
        # avoid dumping the full raw response into state and the console.
        thought = next(
            (ln.strip() for ln in raw.splitlines() if ln.strip()), raw[:120]
        )
        print("[Warning: LLM response did not match expected ReAct format — using fallback]")

    # ── Console trace (required by spec) ─────────────────────────────────────
    sep = "=" * 62
    print(f"\n{sep}")
    print(f"  ITERATION {state['iteration_count'] + 1}")
    print(sep)
    print(f"Thought: {thought}")

    # ── Safety guard: stop when the iteration limit is reached ───────────────
    # iteration_count has not yet been incremented here; checking
    # >= (max_iterations - 1) means this is the Nth LLM call, so we must
    # not dispatch another tool — return the best answer we have so far.
    if final_m or state["iteration_count"] >= state["max_iterations"] - 1:
        if final_m:
            answer = final_m.group(1).strip()
        else:
            # Guard triggered — best effort answer from observations
            answer = (
                "Iteration limit reached. Summary of findings: "
                + " | ".join(state["observations"])
            )
        print(f"Final Answer: {answer}")
        return {"final_answer": answer}

    # ── Extract tool call ─────────────────────────────────────────────────────
    raw_action = action_m.group(1).strip() if action_m else "unknown"
    # Strip function-call syntax: "tool_name(args)" → "tool_name"
    action = re.sub(r'\(.*\)', '', raw_action).strip().lower()
    action_input = input_m.group(1).strip() if input_m else ""

    print(f"Action: {action}")
    print(f"Action Input: {action_input}")

    return {
        "thoughts": [thought],
        "actions": [action],
        "action_inputs": [action_input],
        "iteration_count": state["iteration_count"] + 1,
    }


def tool_dispatcher(state: AgentState) -> dict:
    """Dispatcher node — calls the tool named in the last action."""
    last_action = state["actions"][-1].strip().lower()
    last_input = state["action_inputs"][-1]

    tool_fn = TOOLS.get(last_action)
    if tool_fn:
        observation = tool_fn(last_input)
    else:
        observation = (
            f"Error: unknown tool '{last_action}'. "
            f"Available tools: {list(TOOLS.keys())}"
        )

    print(f"Observation: {observation}")
    return {"observations": [observation]}


# ═══════════════════════════════════════════════════════════════════════════════
# CONDITIONAL EDGE
# ═══════════════════════════════════════════════════════════════════════════════
def should_continue(state: AgentState) -> str:
    """Route to tool dispatcher if more steps needed, else END.

    Routing decision:
    - 'end'  → final_answer is set (either a natural finish OR the safety guard
                inside llm_node triggered and set final_answer before returning)
    - 'tool' → LLM chose an action; tool_dispatcher must be called next

    Note: the iteration-limit guard lives entirely inside llm_node, which always
    sets final_answer when the limit is reached, so no duplicate check is needed
    here.
    """
    if state.get("final_answer"):
        return "end"
    return "tool"


# ═══════════════════════════════════════════════════════════════════════════════
# GRAPH CONSTRUCTION
# ═══════════════════════════════════════════════════════════════════════════════
def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("llm", llm_node)
    graph.add_node("tools", tool_dispatcher)

    graph.set_entry_point("llm")

    # After LLM: final answer → END, tool needed → dispatcher
    graph.add_conditional_edges(
        "llm",
        should_continue,
        {"tool": "tools", "end": END},
    )

    # After dispatcher: always loop back to LLM
    graph.add_edge("tools", "llm")

    return graph.compile()


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC RUNNER
# ═══════════════════════════════════════════════════════════════════════════════
def run_agent(query: str, max_iterations: int = 6) -> str:
    """Run the ReAct agent on a single query and return the final answer.

    Args:
        query: The developer question to answer.
        max_iterations: Maximum number of LLM reasoning steps allowed before
                        the safety guard fires and returns a best-effort answer.
                        Defaults to 6 as required by the assignment spec.
    """
    app = build_graph()

    initial_state: AgentState = {
        "query": query,
        "thoughts": [],
        "actions": [],
        "action_inputs": [],
        "observations": [],
        "final_answer": None,
        "iteration_count": 0,
        "max_iterations": max_iterations,
    }

    header = "#" * 62
    print(f"\n{header}")
    print(f"  QUERY: {query}")
    print(header)

    final_state = app.invoke(initial_state)
    answer = final_state.get("final_answer", "No answer generated.")

    print(f"\n{'─' * 62}")
    print("FINAL ANSWER:")
    print(answer)
    print("─" * 62)
    return answer


# ═══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT  (M4 — run all 4 test queries)
# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    TEST_QUERIES = [
        # Query 1 → story_estimator
        "Estimate the effort for adding a CSV export feature to the admin dashboard",

        # Query 2 → tech_stack_advisor
        "What stack should I use to build a real-time notification system?",

        # Query 3 → doc_summariser
        (
            "Summarise this doc: LangGraph is a library for building stateful, "
            "multi-actor applications with LLMs, built on top of LangChain. "
            "It extends the LangChain Expression Language with the ability to "
            "coordinate multiple chains or actors across multiple steps of "
            "computation in a cyclic manner. It is inspired by Pregel and "
            "Apache Beam. The public interface draws inspiration from NetworkX. "
            "LangGraph is built for production use cases and provides "
            "fine-grained control over both the flow and state of your "
            "application, making it easy to build reliable agentic systems."
        ),

        # Query 4 → story_estimator + tech_stack_advisor (both tools in sequence)
        "I need to add OAuth login — what tech should I use and how much effort will it take?",
    ]

    for q in TEST_QUERIES:
        run_agent(q)

    # ── Guard demonstration: max_iterations=2 forces the limit to fire ────────
    # This query naturally needs 3 tools (tech_stack_advisor + story_estimator +
    # doc_summariser). With max_iterations=2 only 1 tool call completes before
    # the guard fires on the 2nd LLM call, producing a best-effort summary.
    print("\n" + "#" * 62)
    print("  GUARD TEST (max_iterations=2)")
    print("#" * 62)
    run_agent(
        "Recommend a stack for a real-time chat app, estimate the story "
        "points, and also summarise the LangGraph docs for me.",
        max_iterations=2,
    )
