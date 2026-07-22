
from src.assignment_graph import build_assignment_graph

QUERIES = [
    "What is trunk-based development and why do teams adopt it?",
    "How does technical debt accumulate and how should teams address it?",
    "What is the difference between microservices and a monolith?",
    "What are the current interest rates set by the Federal Reserve?",
]


def main() -> None:
    app = build_assignment_graph()
    for query in QUERIES:
        print("\n" + "=" * 60)
        print(f"❓ Question: {query}")
        print("=" * 60)
        result = app.invoke({"question": query})
        print(f"\n✅ Answer:\n{result['generation']}")
        print("\n🧭 Grading trace:")
        for item in result.get("grading_trace", []):
            print(f"- Doc {item['doc_index']}: {'relevant' if item['relevant'] else 'irrelevant'}")


if __name__ == "__main__":
    main()
