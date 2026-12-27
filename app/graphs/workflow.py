from langgraph.graph import StateGraph, START, END

from app.graphs.state import AgentState
from app.agents.supervisor import supervisor_node
from app.agents.synthesis import synthesis_node

from app.agents.workers import (
    research_node,
    analysis_node,
    task_node,
)


def route_agent(state: AgentState) -> str:
    return state["next_agent"]


def build_graph(checkpointer=None):

    builder = StateGraph(AgentState)

    builder.add_node("supervisor", supervisor_node)
    builder.add_node("research", research_node)
    builder.add_node("analysis", analysis_node)
    builder.add_node("task", task_node)
    builder.add_node("synthesis", synthesis_node)

    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        route_agent,
        {
            "research": "research",
            "analysis": "analysis",
            "task": "task",
            "finish": "synthesis",
        },
    )

    builder.add_edge("research", "supervisor")
    builder.add_edge("analysis", "supervisor")
    builder.add_edge("task", "supervisor")

    builder.add_edge("synthesis", END)

    return builder.compile(checkpointer=checkpointer)


graph = build_graph()
