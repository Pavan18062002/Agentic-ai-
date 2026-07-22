
import os
import re
import sqlite3
from typing import Any, Literal, Optional, TypedDict

try:
    from dotenv import load_dotenv  # type: ignore[import-not-found]  # pylint: disable=import-error
except ImportError:  # pragma: no cover - optional dependency for static analysis
    def load_dotenv() -> bool:
        return False

try:
    from langchain_community.utilities import SQLDatabase  # type: ignore[import-not-found]  # pylint: disable=import-error
except ImportError:  # pragma: no cover - optional dependency for static analysis
    class SQLDatabase:  # type: ignore[no-redef]
        @staticmethod
        def from_uri(_: str) -> "SQLDatabase":
            raise ImportError("Install langchain-community to use the SQL schema loader.")

try:
    from langchain_openai import ChatOpenAI  # type: ignore[import-not-found]  # pylint: disable=import-error
except ImportError:  # pragma: no cover - optional dependency for static analysis
    class ChatOpenAI:  # type: ignore[no-redef]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            raise ImportError("Install langchain-openai to use the LLM generator.")

try:
    from langchain_core.messages import SystemMessage, HumanMessage  # type: ignore[import-not-found]  # pylint: disable=import-error
except ImportError:  # pragma: no cover - optional dependency for static analysis
    class SystemMessage:  # type: ignore[no-redef]
        def __init__(self, content: str) -> None:
            self.content = content

    class HumanMessage:  # type: ignore[no-redef]
        def __init__(self, content: str) -> None:
            self.content = content

try:
    from langgraph.graph import StateGraph, END  # type: ignore[import-not-found]  # pylint: disable=import-error
except ImportError:  # pragma: no cover - optional dependency for static analysis
    class StateGraph:  # type: ignore[no-redef]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            raise ImportError("Install langgraph to build the workflow graph.")

    END = "END"

load_dotenv()

# ── Constants ──────────────────────────────────────────────────────────────────
DB_PATH = "analytics.db"
MAX_RETRY = 2

FORBIDDEN_VERBS = {
    "DROP", "DELETE", "UPDATE", "INSERT",
    "ALTER", "CREATE", "TRUNCATE", "REPLACE"
}

SQL_KEYWORDS = {
    "SELECT", "FROM", "WHERE", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "FULL",
    "CROSS", "ON", "AND", "OR", "NOT", "IN", "LIKE", "BETWEEN", "IS", "NULL",
    "AS", "GROUP", "BY", "ORDER", "HAVING", "LIMIT", "OFFSET", "DISTINCT",
    "CASE", "WHEN", "THEN", "ELSE", "END", "COUNT", "SUM", "AVG", "MIN", "MAX",
    "COALESCE", "IFNULL", "CAST", "EXISTS", "ALL", "ANY", "UNION", "INTERSECT",
    "EXCEPT", "ASC", "DESC", "TRUE", "FALSE", "WITH", "OVER", "PARTITION",
    "USING", "NATURAL", "STRFTIME", "DATE", "DATETIME", "ROUND", "UPPER",
    "LOWER", "LENGTH", "SUBSTR", "TRIM", "REPLACE", "TYPEOF", "IIF"
}


# ── State ──────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    question: str
    schema: str
    sql: Optional[str]
    validation_error: Optional[str]
    rows: Optional[list]
    final_answer: Optional[str]
    retry_count: int


# ── DB helpers ─────────────────────────────────────────────────────────────────

def load_schema() -> str:
    db = SQLDatabase.from_uri(f"sqlite:///{DB_PATH}")
    return db.get_table_info()


def get_db_schema_dict() -> dict:
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [r[0] for r in cur.fetchall()]
    result = {}
    for t in tables:
        cur.execute(f"PRAGMA table_info({t})")
        result[t] = [r[1] for r in cur.fetchall()]
    conn.close()
    return result


# ── SQL helpers ────────────────────────────────────────────────────────────────

def clean_sql(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r"^```(?:sql)?", "", raw, flags=re.IGNORECASE).strip()
    raw = re.sub(r"```$", "", raw).strip()
    return raw


def strip_literals(sql: str) -> str:
    sql = re.sub(r"'[^']*'", "''", sql)
    sql = re.sub(r'"[^"]*"', '""', sql)
    sql = re.sub(r'--[^\n]*', ' ', sql)
    sql = re.sub(r'/\*.*?\*/', ' ', sql, flags=re.DOTALL)
    return sql


def extract_referenced_tables(sql: str) -> list:
    clean = strip_literals(sql)
    return [
        m.group(1).lower()
        for m in re.finditer(
            r'\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)', clean, re.IGNORECASE
        )
    ]


# ── Node: SQL Generator ────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert SQL generator for a SQLite project-management database.

STRICT RULES:
1. Output ONLY a single raw SQL SELECT statement — no explanation, no markdown fences.
2. Never use DDL or DML: no DROP, DELETE, UPDATE, INSERT, ALTER, CREATE, TRUNCATE.
3. Use ONLY tables and columns that exist in the schema below.
4. Use proper JOIN ON clauses based on the foreign-key relationships shown.
5. If you receive a validator error, fix EXACTLY what the error describes — nothing else.

Schema:
{schema}
"""


def get_llm() -> ChatOpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Add it to the .env file.")
    return ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=api_key)


def generate_node(state: AgentState) -> AgentState:
    llm    = get_llm()
    system = SystemMessage(content=SYSTEM_PROMPT.format(schema=state["schema"]))

    if state.get("validation_error"):
        human_content = (
            f"Question: {state['question']}\n\n"
            f"Your previous SQL was rejected by the validator.\n"
            f"Validator error: {state['validation_error']}\n\n"
            f"Fix the error and return ONLY the corrected SQL SELECT statement."
        )
    else:
        human_content = (
            f"Question: {state['question']}\n\n"
            f"Return ONLY the SQL SELECT statement, no explanation."
        )

    response = llm.invoke([system, HumanMessage(content=human_content)])
    return {**state, "sql": clean_sql(response.content), "validation_error": None}


# ── Node: SQL Validator ────────────────────────────────────────────────────────

def validate_node(state: AgentState) -> AgentState:
    sql         = state["sql"] or ""
    schema_dict = get_db_schema_dict()
    clean       = strip_literals(sql)
    error       = None

    # Check 1: Syntax via sqlite3 EXPLAIN  ← FIRST as per assignment spec
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(f"EXPLAIN {sql}")
    except sqlite3.Error as exc:
        error = f"SQL syntax error: {exc}"
    finally:
        conn.close()

    # Check 2: Forbidden verbs  ← SECOND as per assignment spec
    if not error:
        for verb in FORBIDDEN_VERBS:
            if re.search(rf'\b{verb}\b', clean, re.IGNORECASE):
                error = (
                    f"SQL contains forbidden verb {verb.upper()}. "
                    f"Only SELECT statements are permitted."
                )
                break

    # Check 3: Table names exist
    if not error:
        known_tables = list(schema_dict.keys())
        for tbl in extract_referenced_tables(sql):
            if tbl not in schema_dict:
                error = (
                    f"Table '{tbl}' does not exist. "
                    f"Available tables: {', '.join(known_tables)}"
                )
                break

    # Check 4: Column names exist
    if not error:
        referenced_tables = extract_referenced_tables(sql)
        all_valid_cols = {
            col.lower()
            for tbl in referenced_tables if tbl in schema_dict
            for col in schema_dict[tbl]
        }

        # 4a: qualified table.column
        for m in re.finditer(
            r'\b([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)\b',
            strip_literals(sql)
        ):
            tbl = m.group(1).lower()
            col = m.group(2).lower()
            if tbl in schema_dict:
                valid_cols = [c.lower() for c in schema_dict[tbl]]
                if col not in valid_cols:
                    error = (
                        f"Column '{col}' does not exist in table '{tbl}'. "
                        f"Available columns: {', '.join(schema_dict[tbl])}"
                    )
                    break

        # 4b: bare identifiers in SELECT list
        if not error:
            select_match = re.search(
                r'\bSELECT\b(.*?)\bFROM\b', clean, re.IGNORECASE | re.DOTALL
            )
            if select_match:
                select_body = select_match.group(1)
                bare_body   = re.sub(r'\b[a-zA-Z_]\w*\.[a-zA-Z_]\w*\b', '', select_body)
                bare_body   = re.sub(r'\bAS\s+[a-zA-Z_]\w*\b', '', bare_body, flags=re.IGNORECASE)
                for word in re.findall(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\b', bare_body):
                    if (word.upper() in SQL_KEYWORDS
                            or word.lower() in {t.lower() for t in schema_dict}):
                        continue
                    if word.lower() not in all_valid_cols and all_valid_cols:
                        error = (
                            f"Column '{word}' does not exist in the referenced "
                            f"tables ({', '.join(referenced_tables)}). "
                            f"Available columns: {', '.join(sorted(all_valid_cols))}"
                        )
                        break

    new_retry = state["retry_count"] + (1 if error else 0)
    return {**state, "validation_error": error, "retry_count": new_retry}


# ── Conditional edge ───────────────────────────────────────────────────────────

def route_after_validation(
    state: AgentState,
) -> Literal["execute_node", "generate_node", "finalize_node"]:
    if state["validation_error"] is None:
        return "execute_node"
    if state["retry_count"] < MAX_RETRY:
        return "generate_node"
    return "finalize_node"


# ── Node: Executor ─────────────────────────────────────────────────────────────

def execute_node(state: AgentState) -> AgentState:
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    cur.execute(state["sql"])
    rows = cur.fetchall()
    conn.close()
    return {**state, "rows": rows}


# ── Node: Finalizer ────────────────────────────────────────────────────────────

def finalize_node(state: AgentState) -> AgentState:
    if state.get("validation_error"):
        return {**state, "final_answer": (
            "Unable to generate valid SQL after 2 attempts. "
            "Please rephrase your question."
        )}

    llm = get_llm()
    summary = llm.invoke(
        f"Question: {state['question']}\n"
        f"SQL result rows (column order matches the SELECT clause): {state['rows']}\n\n"
        f"Write 1-3 plain-English sentences that accurately describe EACH row "
        f"in the result individually. "
        f"Do NOT aggregate, average, or combine the rows into a single number. "
        f"Do NOT invent or calculate any number not present in the result rows. "
        f"If a row contains a single number, state that exact number — do not change it. "
        f"You must be consistent — do not state two different values for the same fact. "
        f"Report only what is explicitly shown in the rows above. "
        f"No SQL, no markdown."
    ).content.strip()

    answer = (
        f"**SQL Query**\n"
        f"```sql\n{state['sql']}\n```\n\n"
        f"**Raw Results**\n"
        f"{state['rows']}\n\n"
        f"**Summary**\n"
        f"{summary}"
    )
    return {**state, "final_answer": answer}


# ── Graph ──────────────────────────────────────────────────────────────────────

def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("generate_node", generate_node)
    graph.add_node("validate_node", validate_node)
    graph.add_node("execute_node",  execute_node)
    graph.add_node("finalize_node", finalize_node)

    graph.set_entry_point("generate_node")
    graph.add_edge("generate_node", "validate_node")

    # Route to execution when validation succeeds, back to generation when a retry is allowed,
    # and to finalization once the retry budget is exhausted.
    graph.add_conditional_edges(
        "validate_node",
        route_after_validation,
        {
            "execute_node":  "execute_node",
            "generate_node": "generate_node",
            "finalize_node": "finalize_node",
        },
    )

    graph.add_edge("execute_node",  "finalize_node")
    graph.add_edge("finalize_node", END)

    return graph.compile()


# ── Runner ─────────────────────────────────────────────────────────────────────

def run_query(graph_app, question: str) -> None:
    print(f"\n{'═' * 65}")
    print(f"  Q: {question}")
    print(f"{'═' * 65}")

    result = graph_app.invoke({
        "question":         question,
        "schema":           load_schema(),
        "sql":              None,
        "validation_error": None,
        "rows":             None,
        "final_answer":     None,
        "retry_count":      0,
    })

    print(result["final_answer"])
    if result["retry_count"] > 0:
        print(f"\n  ℹ️  Retries used: {result['retry_count']}")


def run_agent(question: str) -> dict[str, Any]:
    workflow = build_graph()
    result = workflow.invoke({
        "question":         question,
        "schema":           load_schema(),
        "sql":              None,
        "validation_error": None,
        "rows":             None,
        "final_answer":     None,
        "retry_count":      0,
    })
    return {
        "answer": result["final_answer"],
        "retry_count": result["retry_count"],
    }


# ── Main ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    compiled_workflow = build_graph()

    queries = [
        "How many tasks are currently blocked?",
        "List all tasks along with the name of the team member assigned to each.",
        "Show me all high or critical priority projects.",
        "What is the average story points per assignee?",
    ]

    for q in queries:
        run_query(compiled_workflow, q)
