from langgraph.graph import StateGraph, END
from src.state import GraphState
from src.assignment_pipeline import retrieve_node, grade_node, generate_node


def build_assignment_graph():
    graph = StateGraph(GraphState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("grade", grade_node)
    graph.add_node("generate", generate_node)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "grade")

    def route_after_grade(state: GraphState) -> str:
        if state.get("is_relevant"):
            print("   ✅ Routing → generate")
            return "generate"
        print("   ⚠️  Routing → generate")
        return "generate"

    graph.add_conditional_edges("grade", route_after_grade, {"generate": "generate"})
    graph.add_edge("generate", END)
    return graph.compile()
