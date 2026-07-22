import sys
from dotenv import load_dotenv
load_dotenv()

from agent.graph import app

FEATURE_A = "Add email notifications when a task's status changes to blocked"
FEATURE_B = "Build a CSV export for the project backlog with filters by status and assignee"

DIVIDER = "=" * 60
THIN    = "-" * 60


# ── Display Helpers ───────────────────────────────────────────────────────────

def _print_header():
    print(f"\n{DIVIDER}")
    print("  Feature Scoping Agent")
    print(DIVIDER)
    print("  Powered by LangGraph + OpenAI")
    print("  Type your feature request below.")
    print("  Type 'quit' or 'exit' to stop.\n")


def _print_plan(plan: list):
    print(f"\n{DIVIDER}")
    print("  📋  PLAN")
    print(DIVIDER)
    for i, step in enumerate(plan, 1):
        print(f"\n  Step {i}: {step['step_name']}")
        print(f"    Description        : {step['description']}")
        print(f"    Expected Output    : {step['expected_output']}")
        print(f"    Acceptance Criteria: {step['acceptance_criteria']}")


def _print_execution_log(execution_log: list):
    print(f"\n{DIVIDER}")
    print("  ⚙️   EXECUTION LOG")
    print(DIVIDER)
    for entry in execution_log:
        if isinstance(entry, dict):
            print(f"\n  ✅ {entry.get('label', 'Execution step')}")
            print(f"    Technical Approach : {entry.get('technical_approach', '')}")
            print(f"    Dependencies       : {entry.get('dependencies', '')}")
            print(f"    Effort Estimate    : {entry.get('effort_estimate', '').upper()}")
        else:
            print(f"\n  ✅ {entry}")


def _print_review(review: dict):
    score = review["coverage_score"]
    score_icon = "🟢" if score >= 4 else "🟡" if score == 3 else "🔴"
    rec = review["recommendation"]
    rec_icon = "✅" if rec == "Approved for development" else "⚠️"

    print(f"\n{DIVIDER}")
    print("  🔍  FINAL REVIEW")
    print(DIVIDER)
    print(f"\n  {score_icon} Coverage Score  : {score}/5")
    print("\n  Gaps Identified :")
    if review["gaps"]:
        for gap in review["gaps"]:
            print(f"    ⚠️  {gap}")
    else:
        print("    ✅ No gaps identified")
    print(f"\n  {rec_icon} Recommendation  : {rec}")


def _print_summary(execution_log: list, review: dict):
    print(f"\n{DIVIDER}")
    print("  📊  SUMMARY")
    print(DIVIDER)
    print(f"  Total Steps    : {len(execution_log)}")
    print(f"  Coverage Score : {review['coverage_score']}/5")
    print(f"  Recommendation : {review['recommendation']}")
    print(f"{DIVIDER}\n")


# ── Core Runner ───────────────────────────────────────────────────────────────

def run_feature(label: str, request: str) -> None:
    """Runs the agent for a single feature request and prints all output."""
    print(f"\n{DIVIDER}")
    print(f"  🚀  {label}")
    print(f"  Request: {request[:80]}{'...' if len(request) > 80 else ''}")
    print(DIVIDER)

    result = app.invoke({
        "request": request,
        "plan": [],
        "current_step_idx": 0,
        "execution_log": [],
        "review": {},
    })

    _print_plan(result["plan"])
    _print_execution_log(result["execution_log"])
    _print_review(result["review"])
    _print_summary(result["execution_log"], result["review"])


# ── Input Helper ──────────────────────────────────────────────────────────────

def _get_user_request() -> str:
    print("  Enter your feature request (press Enter twice when done):")
    print(f"  {THIN}")
    lines = []
    while True:
        try:
            line = input("  > ")
        except (EOFError, KeyboardInterrupt):
            print("\n\n  Exiting. Goodbye! 👋")
            sys.exit(0)

        if line.strip().lower() in ("quit", "exit"):
            print("\n  Exiting. Goodbye! 👋\n")
            sys.exit(0)

        if line.strip() == "" and lines:
            break

        if line.strip():
            lines.append(line.strip())

    return " ".join(lines)


# ── Auto Mode (runs both test features non-interactively) ─────────────────────

def run_auto() -> None:
    """Runs Feature A and Feature B automatically — used for evaluation."""
    print(f"\n{DIVIDER}")
    print("  Feature Scoping Agent — Auto Mode")
    print(f"{DIVIDER}")
    run_feature("Feature A", FEATURE_A)
    run_feature("Feature B", FEATURE_B)


# ── Interactive Mode ──────────────────────────────────────────────────────────

def main() -> None:
    """Interactive loop — default mode when called with no arguments."""
    _print_header()

    while True:
        request = _get_user_request()

        if not request:
            print("\n  ⚠️  No input provided. Please try again.\n")
            continue

        try:
            run_feature("Feature Scoping Agent", request)
        except (RuntimeError, ValueError, KeyError, IndexError, OSError) as e:
            print(f"\n  ❌ Error running agent: {e}")
            print("  Please check your API key and try again.\n")

        print("  Run another feature request? (yes / no)")
        try:
            again = input("  > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n\n  Exiting. Goodbye! 👋")
            sys.exit(0)

        if again not in ("yes", "y"):
            print("\n  Goodbye! 👋\n")
            break

        print()
