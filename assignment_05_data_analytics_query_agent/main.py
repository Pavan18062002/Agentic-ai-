
"""
main.py — Interactive CLI for the Data Analytics Query Agent
Usage: py main.py
"""

try:
    from agent import run_agent  # type: ignore[attr-defined]  # pylint: disable=import-error,no-name-in-module
except Exception as exc:  # pylint: disable=broad-except
    def run_agent(question: str):
        raise RuntimeError(f"Unable to import the agent runtime: {exc}") from exc

DIVIDER = "-" * 55

EXAMPLES = [
    "Which tasks are currently blocked and who is assigned to them?",
    "List all active projects with their team leads and budgets.",
    "Which team members work in the Engineering department?",
    "How many tasks does each project have?",
    "Show all critical incidents and who they are assigned to.",
    "Who has the most tasks assigned to them?",
]


def show_welcome():
    print("\nData Analytics Query Agent")
    print("Ask questions about your projects, tasks, team members, or incidents.")
    print("Type 'examples' to see sample questions or 'exit' to quit.\n")


def show_examples():
    print("\nSample questions you can ask:")
    for i, q in enumerate(EXAMPLES, start=1):
        print(f"  {i}. {q}")
    print()


def main():
    show_welcome()

    while True:
        try:
            question = input("Your question: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        if not question:
            print("Please enter a question.\n")
            continue

        if question.lower() in {"exit", "quit", "q", "bye"}:
            print("Goodbye!")
            break

        if question.lower() in {"examples", "example", "help"}:
            show_examples()
            continue

        print(f"\n{DIVIDER}")

        try:
            result = run_agent(question)
        except RuntimeError as exc:
            print(f"Something went wrong: {exc}\n")
            continue

        print(f"\n{DIVIDER}")
        print("Answer:\n")
        print(result["answer"])
        print(f"\n{DIVIDER}")

        if result["retry_count"] > 0:
            print(f"Note: Agent retried {result['retry_count']} time(s) to get this answer.\n")
        else:
            print("Answered on the first attempt.\n")


if __name__ == "__main__":
    main()
