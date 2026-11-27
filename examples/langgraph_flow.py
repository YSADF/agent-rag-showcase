"""Runnable LangGraph topology excerpt; no private model/tool loop is included.

The full project delegates document_operator to its persisted runtime. This
example only compiles the public stage topology and exposes its checkpoint API.
"""

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    run_id: str
    plan: list[str]
    status: str
    quality_passed: bool


def route_after_operator(state: AgentState) -> str:
    """Only completed model/tool execution reaches the outer quality stage."""
    return "critic" if state.get("status") == "completed" else "end"


def build_graph(checkpointer: Any = None):
    """Compile the six-stage graph, optionally with a LangGraph checkpointer."""
    from langgraph.graph import END, START, StateGraph

    async def supervisor(state: AgentState) -> dict:
        return {}

    async def planner(state: AgentState) -> dict:
        return {
            "plan": [
                "retrieve_evidence",
                "execute_allowed_tools",
                "validate_grounding",
                "report_result",
            ]
        }

    async def document_analyst(state: AgentState) -> dict:
        return {}

    async def document_operator(state: AgentState) -> dict:
        # The private persisted runtime executes the real model/tool loop.
        return {"status": state.get("status", "interrupted")}

    async def critic(state: AgentState) -> dict:
        return {"quality_passed": state.get("status") == "completed"}

    async def report_writer(state: AgentState) -> dict:
        return {}

    builder = StateGraph(AgentState)
    for name, node in (
        ("supervisor", supervisor),
        ("planner", planner),
        ("document_analyst", document_analyst),
        ("document_operator", document_operator),
        ("critic", critic),
        ("report_writer", report_writer),
    ):
        builder.add_node(name, node)

    builder.add_edge(START, "supervisor")
    builder.add_edge("supervisor", "planner")
    builder.add_edge("planner", "document_analyst")
    builder.add_edge("document_analyst", "document_operator")
    builder.add_conditional_edges(
        "document_operator",
        route_after_operator,
        {"critic": "critic", "end": END},
    )
    builder.add_edge("critic", "report_writer")
    builder.add_edge("report_writer", END)
    return builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    try:
        graph = build_graph()
    except ImportError as exc:
        raise SystemExit(
            "Install the optional dependency: "
            "python -m pip install -r requirements-langgraph.txt"
        ) from exc
    print("Compiled LangGraph nodes:", ", ".join(graph.get_graph().nodes))
