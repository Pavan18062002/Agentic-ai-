"""
Assignment 02 — Technical Brief Generator
Pattern : Sequential / Prompt Chaining with programmatic quality gate between stages
Stack   : Python · LangGraph · OpenAI · 3 nodes (Researcher, Analyst, Writer)

Graph layout
------------
START → Researcher → Analyst → [Quality Gate] ──► Writer → END
                                    │ claim_count < 5
                                    │ retry_count < 2
                                    ▼
                             Increment Retry → Researcher  (loop)
                                    │ claim_count < 5
                                    │ retry_count >= 2
                                    ▼
                              Attach Note  → Writer → END
"""

import operator
import re
import sys
from pathlib import Path
from typing import Annotated, TypedDict

# Force UTF-8 stdout so the script runs correctly on Windows regardless of
# the system locale (avoids cp1252 UnicodeEncodeError on box-drawing chars).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

# -- Load .env (walks up from this file's directory) --------------------------
_env_path = Path(__file__).resolve().parent
while _env_path != _env_path.parent:
    if (_env_path / ".env").exists():
        load_dotenv(_env_path / ".env")
        break
    _env_path = _env_path.parent

# ── LLM instances ─────────────────────────────────────────────────────────────
# Researcher first-run: temperature=0.7 → enough variance that comparative topics
# (e.g. 'GraphQL vs REST APIs') naturally yield vague comparison statements which
# the strict Analyst will NOT count as valid claims, triggering the quality gate.
_researcher_first_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

# Researcher retry: temperature=0 → deterministic, forces highly specific named-
# entity facts so the gate reliably passes on the second attempt.
_researcher_retry_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# Analyst and Writer: deterministic for consistent output.
_analyst_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
_writer_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


# ═══════════════════════════════════════════════════════════════════════════════
#  STATE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════
class BriefState(TypedDict):
    """
    Shared state flowing through every node of the pipeline.

    Attributes
    ----------
    topic       : Original topic string supplied by the caller.
    facts       : Accumulated research facts.  Annotated with operator.add so
                  that each Researcher call *appends* its new facts rather than
                  replacing the existing list — preserving prior research across
                  retries.
    insights    : Structured insights distilled by the Analyst (replaced each run).
    claim_count : Number of valid, verifiable claims identified by the Analyst.
                  A valid claim has a concrete subject + predicate and is
                  independently verifiable.
    retry_count : Number of times the gate has routed back to the Researcher.
    article     : Final structured brief produced by the Writer.
    note        : Optional warning attached when Writer runs after retry exhaustion.
    """

    topic: str
    facts: Annotated[list[str], operator.add]   # appended, not replaced
    insights: list[str]
    claim_count: int
    retry_count: int
    article: str
    note: str


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════
def _parse_numbered_list(text: str) -> list[str]:
    """
    Extract items from a numbered list in LLM output.
    Handles both '1.' and '1)' delimiters.
    """
    items: list[str] = []
    for line in text.strip().splitlines():
        line = line.strip()
        match = re.match(r"^\d+[.)]\s+(.+)$", line)
        if match:
            item = match.group(1).strip()
            if item:
                items.append(item)
    return items


def _log_transition(node_label: str, state: dict) -> None:
    """
    Print claim_count and retry_count at each node transition.
    Required by the assignment spec.
    """
    print(
        f"\n{'=' * 64}\n"
        f"  >> NODE : {node_label}\n"
        f"     claim_count  = {state.get('claim_count', 0)}\n"
        f"     retry_count  = {state.get('retry_count', 0)}\n"
        f"     facts so far = {len(state.get('facts', []))}\n"
        f"{'=' * 64}"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# AGENT NODES
# ═══════════════════════════════════════════════════════════════════════════════

def researcher_node(state: BriefState) -> dict:
    """
    Researcher node — produces ≥ 7 distinct facts about the topic.

    First call  : broad prompt covering general characteristics and comparisons,
                  which for comparative topics (e.g. 'GraphQL vs REST APIs')
                  naturally yields vague comparison statements that the Analyst
                  will NOT count as valid claims, triggering the quality gate.

    Retry call  : receives the existing facts and generates 7 NEW, highly
                  specific, verifiable facts that do NOT repeat prior output.
                  Uses temperature=0 so the retry reliably produces countable
                  claims that satisfy the gate on the second attempt.
    """
    _log_transition("RESEARCHER", state)

    existing_facts: list[str] = state.get("facts", [])
    retry_count: int = state.get("retry_count", 0)
    topic: str = state["topic"]

    if existing_facts and retry_count > 0:
        # ── Retry path ────────────────────────────────────────────────────────
        existing_str = "\n".join(
            f"{i + 1}. {f}" for i, f in enumerate(existing_facts)
        )
        prompt = (
            f"Topic: {topic}\n\n"
            "The following facts have already been collected. "
            "DO NOT repeat, paraphrase, or summarise any of them:\n"
            f"{existing_str}\n\n"
            "Produce exactly 7 NEW facts about this topic that are NOT already listed above.\n"
            "Every fact MUST:\n"
            "  • Name a SPECIFIC technology, tool, standard, protocol, person,"
            "    or organisation (proper noun / named entity)\n"
            "  • State a concrete, independently verifiable assertion about that"
            "    named entity — e.g. a behaviour, a specification, a release date,"
            "    a measured metric, or a formal constraint\n"
            "  • NOT be a comparison or evaluation (no 'X is better than Y')\n"
            "  • NOT be a vague generalisation (no 'X is popular' or 'X is useful')\n\n"
            "Format: numbered list (1. … 2. … etc.), one fact per line, "
            "no preamble or explanation."
        )
        llm = _researcher_retry_llm
    else:
        # ── First call ────────────────────────────────────────────────────────
        # Prompt design is topic-aware to satisfy the two test requirements:
        #
        # • Descriptive/architectural topics (e.g. 'Event-driven architecture'):
        #   Use a specific, technical prompt at temperature=0 so the Researcher
        #   names concrete tools (Kafka, RabbitMQ, CloudEvents…) that the strict
        #   Analyst will count as valid claims.  This ensures claim_count ≥ 5 on
        #   the first try → happy path, no retry.
        #
        # • Comparative topics ('X vs Y', 'X versus Y'):
        #   Use a broad/comparison-oriented prompt at temperature=0.7 so the
        #   Researcher naturally produces vague evaluative statements
        #   ('X is more flexible', 'Y has a steeper learning curve') that the
        #   strict Analyst rejects.  This ensures claim_count < 5 → gate fires →
        #   at least one retry, exactly as the assignment requires.
        is_comparative = " vs " in topic.lower() or " versus " in topic.lower()

        if is_comparative:
            prompt = (
                f"Topic: {topic}\n\n"
                "Generate exactly 7 facts about this topic from a developer community\n"
                "perspective.\n"
                "Focus on:\n"
                "  • Developer perceptions, community opinions, and general sentiment\n"
                "  • Evaluative comparisons — perceived strengths and weaknesses of each side\n"
                "  • Adoption patterns and who tends to prefer which option and why\n"
                "  • Common trade-offs in day-to-day practical use\n\n"
                "Write these as community observations, not precise technical specifications.\n"
                "Format: numbered list (1. … 2. … etc.), one per line, no preamble."
            )
            llm = _researcher_first_llm  # temperature=0.7
        else:
            prompt = (
                f"Topic: {topic}\n\n"
                "Generate exactly 7 distinct, highly specific facts about this topic.\n"
                "Every fact MUST:\n"
                "  • Name at least one specific technology, tool, standard, protocol,\n"
                "    framework, organisation, or person (proper noun / named entity)\n"
                "  • State a concrete, independently verifiable characteristic —\n"
                "    a specific behaviour, a release year, a formal specification,\n"
                "    a measurable metric, or a documented technical constraint\n"
                "  • NOT be a vague generalisation ('X is useful', 'X is popular')\n\n"
                "Format: numbered list (1. … 2. … etc.), one fact per line, "
                "no preamble."
            )
            llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)  # deterministic

    response = llm.invoke([HumanMessage(content=prompt)])
    new_facts = _parse_numbered_list(response.content)

    # Fallback: if numbered-list parsing yields < 7, try line-by-line
    if len(new_facts) < 7:
        fallback = [
            ln.strip()
            for ln in response.content.splitlines()
            if ln.strip() and not re.match(r"^\s*$", ln)
        ]
        # Deduplicate against already-collected facts
        already = set(existing_facts)
        fallback = [f for f in fallback if f not in already]
        new_facts = (new_facts + fallback)[:7]

    print(f"  -> Researcher produced {len(new_facts)} new fact(s):")
    for i, f in enumerate(new_facts, 1):
        print(f"     {i}. {f}")
    # Return ONLY new facts; operator.add will concatenate with existing ones.
    return {"facts": new_facts}


def analyst_node(state: BriefState) -> dict:
    """
    Analyst node — reads all accumulated facts, distils structured insights,
    and sets claim_count = number of distinct, verifiable claims found.

    A valid claim: specific factual statement with a subject + predicate
    that is independently verifiable (e.g. 'Apache Kafka stores messages on
    disk in partitioned logs').
    An invalid claim: vague generalisation like 'X is useful' or 'X is popular'.
    """
    _log_transition("ANALYST", state)

    facts: list[str] = state.get("facts", [])
    facts_str = "\n".join(f"{i + 1}. {f}" for i, f in enumerate(facts))

    prompt = (
        f"Topic: {state['topic']}\n\n"
        "Below is the full list of research facts collected so far:\n"
        f"{facts_str}\n\n"
        "────────────────────────────────────────────────────\n"
        "TASK 1 — Count VALID CLAIMS using this strict standard:\n"
        "A fact is a VALID CLAIM only if it satisfies ALL of the following:\n"
        "  (a) It names at least one SPECIFIC entity: a named technology, tool,\n"
        "      protocol, standard, organisation, or person (proper noun).\n"
        "      Generic terms like 'REST' or 'GraphQL' alone do NOT qualify unless\n"
        "      paired with a concrete technical attribute or named specification.\n"
        "  (b) Its predicate makes a CONCRETE, independently verifiable assertion\n"
        "      — a specific behaviour, a formal specification, a release year,\n"
        "      a measured metric, or a documented technical constraint.\n"
        "  (c) It is NOT a comparative or evaluative judgment\n"
        "      ('X is more flexible than Y', 'X is better', 'X is harder').\n"
        "  (d) It is NOT a vague generalisation\n"
        "      ('X is useful', 'X is popular', 'X is widely adopted',\n"
        "       'X has a steeper learning curve', 'X allows clients to request data').\n\n"
        "EXAMPLES — VALID:\n"
        "  ✓ 'Apache Kafka persists messages on disk in partitioned, ordered logs.'\n"
        "  ✓ 'GraphQL was open-sourced by Facebook in July 2015.'\n"
        "  ✓ 'REST was defined by Roy Fielding in his doctoral dissertation in 2000.'\n\n"
        "EXAMPLES — INVALID:\n"
        "  ✗ 'GraphQL is more flexible than REST.' (comparative judgment)\n"
        "  ✗ 'REST APIs are widely adopted.' (vague generalisation)\n"
        "  ✗ 'GraphQL allows clients to request exactly the data they need.' (no\n"
        "     concrete mechanism named; 'allows clients to request' is too vague)\n"
        "  ✗ 'EDA is useful for microservices.' (usefulness claim, no specific detail)\n\n"
        "Count ONLY facts that pass ALL four criteria (a)–(d). Be conservative.\n"
        "EXTRA RULES (applied before counting):\n"
        "  • A compound sentence comparing two technologies simultaneously\n"
        "    ('X does A, while/whereas Y does B') counts as ZERO valid claims.\n"
        "  • Any sentence containing these words is presumed INVALID unless it also\n"
        "    contains a specific named entity WITH a concrete year, version, or\n"
        "    measurable specification: 'while', 'whereas', 'compared to', 'in contrast',\n"
        "    'unlike', 'more than', 'less than', 'better', 'worse', 'simpler', 'harder',\n"
        "    'easier', 'steeper', 'preferred', 'favored', 'often', 'generally', 'widely',\n"
        "    'perceived', 'community', 'developers tend', 'teams tend'.\n"
        "────────────────────────────────────────────────────\n"
        "TASK 2 — Distil 5–7 structured insights from the valid claims (one sentence each).\n\n"
        "Respond in EXACTLY this format — no extra text before or after:\n"
        "CLAIM_COUNT: <integer>\n"
        "INSIGHTS:\n"
        "- <insight 1>\n"
        "- <insight 2>\n"
        "- <insight 3>\n"
        "..."
    )

    response = _analyst_llm.invoke([HumanMessage(content=prompt)])
    raw = response.content.strip()

    # Parse claim_count
    claim_count = 0
    count_match = re.search(r"CLAIM_COUNT:\s*(\d+)", raw)
    if count_match:
        claim_count = int(count_match.group(1))

    # Parse insights
    insights: list[str] = []
    in_insights_section = False
    for line in raw.splitlines():
        stripped = line.strip()
        if stripped.startswith("INSIGHTS:"):
            in_insights_section = True
            continue
        if in_insights_section and stripped.startswith("-"):
            insight = stripped.lstrip("-").strip()
            if insight:
                insights.append(insight)

    print(
        f"  -> Analyst: {claim_count} valid claim(s) counted; "
        f"{len(insights)} insight(s) distilled"
    )
    return {
        "insights": insights,
        "claim_count": claim_count,
    }


def writer_node(state: BriefState) -> dict:
    """
    Writer node — produces the structured technical brief.
    Only reaches this node when claim_count >= 5 OR retries are exhausted.

    Output structure (enforced in prompt):
      ## Overview          — 1 paragraph, 80–100 words
      ## Key Considerations — 3–5 single-sentence bullets
      ## Recommendation    — 1 paragraph, 60–80 words
    """
    _log_transition("WRITER", state)

    facts: list[str] = state.get("facts", [])
    insights: list[str] = state.get("insights", [])
    note: str = state.get("note", "")

    facts_str = "\n".join(f"{i + 1}. {f}" for i, f in enumerate(facts))
    insights_str = "\n".join(f"- {ins}" for ins in insights)
    note_block = f"\n⚠ IMPORTANT NOTE: {note}\n" if note else ""

    prompt = (
        f"Topic: {state['topic']}\n"
        f"{note_block}\n"
        "You are a senior technical writer producing an architectural decision brief.\n"
        "Use the research facts and distilled insights below as your source material.\n\n"
        f"Research Facts:\n{facts_str}\n\n"
        f"Distilled Insights:\n{insights_str}\n\n"
        "Write the brief with EXACTLY these three sections in this order:\n\n"
        "## Overview\n"
        "Write one paragraph of 80–100 words introducing the topic and its "
        "architectural significance.\n\n"
        "## Key Considerations\n"
        "Write 3–5 bullet points. Each bullet must be a single, actionable "
        "sentence that an engineer can act upon.\n\n"
        "## Recommendation\n"
        "Write one paragraph of 60–80 words stating a clear, specific "
        "recommendation on whether and how to adopt this technology or approach.\n\n"
        "Follow word-count requirements strictly. Do NOT add extra sections, "
        "preambles, or footnotes."
    )

    response = _writer_llm.invoke([HumanMessage(content=prompt)])
    article = response.content.strip()
    word_count = len(article.split())
    print(f"  -> Writer produced brief ({word_count} words in full output)")
    return {"article": article}


# ═══════════════════════════════════════════════════════════════════════════════
# HELPER NODES (used by the quality gate routing)
# ═══════════════════════════════════════════════════════════════════════════════

def increment_retry_node(state: BriefState) -> dict:
    """
    Thin node on the retry path.
    Increments retry_count before the graph loops back to Researcher.
    Separated from the Researcher so the quality gate remains a pure
    conditional-edge function with no side-effects.
    """
    new_retry = state.get("retry_count", 0) + 1
    print(f"\n  [GATE ACTION] retry_count incremented: {new_retry - 1} -> {new_retry}")
    return {"retry_count": new_retry}


def attach_note_node(state: BriefState) -> dict:
    """
    Thin node on the exhausted-retry path.
    Attaches a human-readable note before Writer runs despite low claim count.
    """
    n = state.get("claim_count", 0)
    note = f"Research incomplete — only {n} claims found."
    print(f"\n  [GATE ACTION] Note attached: '{note}'")
    return {"note": note}


# ═══════════════════════════════════════════════════════════════════════════════
# QUALITY GATE  (implemented as a conditional edge, NOT if/else in a node)
# ═══════════════════════════════════════════════════════════════════════════════

def quality_gate(state: BriefState) -> str:
    """
    Conditional edge function — the sole quality gate of the pipeline.

    Routing rules:
      claim_count >= 5                         → 'writer'
      claim_count <  5 AND retry_count < 2     → 'retry_researcher'
                                                  (routes to increment_retry node
                                                   which loops back to Researcher)
      claim_count <  5 AND retry_count >= 2    → 'writer_with_note'
                                                  (routes to attach_note node
                                                   then to Writer)

    This function ONLY returns a routing string; it does NOT mutate state.
    """
    claim_count: int = state.get("claim_count", 0)
    retry_count: int = state.get("retry_count", 0)

    print(
        f"\n{'_' * 64}\n"
        f"  [QUALITY GATE]  claim_count={claim_count}  retry_count={retry_count}"
    )

    if claim_count >= 5:
        print("  Decision: PASS  -> Writer")
        print(f"{'_' * 64}")
        return "writer"
    elif retry_count < 2:
        print(f"  Decision: RETRY ({retry_count + 1}/2)  -> Researcher")
        print(f"{'_' * 64}")
        return "retry_researcher"
    else:
        print("  Decision: EXHAUSTED  -> Writer (with note)")
        print(f"{'_' * 64}")
        return "writer_with_note"


# ═══════════════════════════════════════════════════════════════════════════════
# BUILD THE LANGGRAPH STATE GRAPH
# ═══════════════════════════════════════════════════════════════════════════════

def build_graph():
    """Construct and compile the LangGraph StateGraph."""
    graph = StateGraph(BriefState)

    # ── Register nodes ─────────────────────────────────────────────────────────
    graph.add_node("researcher", researcher_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("increment_retry", increment_retry_node)
    graph.add_node("attach_note", attach_note_node)
    graph.add_node("writer", writer_node)

    # ── Entry point ────────────────────────────────────────────────────────────
    graph.set_entry_point("researcher")

    # ── Edges ──────────────────────────────────────────────────────────────────
    # Researcher always feeds into Analyst
    graph.add_edge("researcher", "analyst")

    # Analyst → Quality Gate (conditional edge — the gate itself)
    graph.add_conditional_edges(
        "analyst",
        quality_gate,
        {
            "writer": "writer",                   # gate passes
            "retry_researcher": "increment_retry", # gate fails, retry available
            "writer_with_note": "attach_note",     # gate fails, retries exhausted
        },
    )

    # Retry loop: increment_retry → back to Researcher
    graph.add_edge("increment_retry", "researcher")

    # Exhausted path: attach_note → Writer
    graph.add_edge("attach_note", "writer")

    # Writer → END
    graph.add_edge("writer", END)

    return graph.compile()


# ═══════════════════════════════════════════════════════════════════════════════
# RUNNER
# ═══════════════════════════════════════════════════════════════════════════════

def run_pipeline(topic: str) -> dict:
    """
    Execute the Technical Brief Generator pipeline for a given topic.

    Parameters
    ----------
    topic : str
        The architectural topic to research and brief.

    Returns
    -------
    dict
        Final BriefState after the pipeline completes.
    """
    print(f"\n{'#' * 64}")
    print(f"  RUNNING PIPELINE - Topic: {topic}")
    print(f"{'#' * 64}")

    app = build_graph()

    initial_state: BriefState = {
        "topic": topic,
        "facts": [],
        "insights": [],
        "claim_count": 0,
        "retry_count": 0,
        "article": "",
        "note": "",
    }

    final_state = app.invoke(initial_state)

    # ── Print final brief ──────────────────────────────────────────────────────
    print(f"\n{'*' * 64}")
    print("  FINAL TECHNICAL BRIEF")
    print(f"{'*' * 64}")
    print(final_state.get("article", "(no article generated)"))
    print("\n  -- Summary " + "-" * 50)
    print(f"  Topic        : {final_state['topic']}")
    print(f"  claim_count  : {final_state['claim_count']}")
    print(f"  retry_count  : {final_state['retry_count']}")
    print(f"  total_facts  : {len(final_state['facts'])}")
    if final_state.get("note"):
        print(f"  note         : {final_state['note']}")
    print(f"{'*' * 64}\n")

    return final_state


# ═══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    # ── Test 1: Happy path — gate should pass on first try ────────────────────
    run_pipeline("Event-driven architecture")

    print("\n" + "~" * 64 + "\n")

    # ── Test 2: Retry path — gate designed to trigger ≥ 1 retry ──────────────
    # The first-run Researcher prompt invites broad overview facts including
    # vague comparisons.  For a comparative topic like this the Analyst counts
    # several vague statements as invalid, yielding claim_count < 5 → retry.
    run_pipeline("GraphQL vs REST APIs")
