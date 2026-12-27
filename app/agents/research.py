from langchain_core.messages import HumanMessage, SystemMessage

from app.graphs.state import AgentState
from app.services.llm import get_llm


def research_node(state: AgentState) -> dict:
    response = get_llm().invoke([
        SystemMessage(content=(
            "You are the NEXUS research agent. "
            "Provide accurate, structured information. "
            "Acknowledge uncertainty. "
            "Do not invent sources or citations."
        )),
        HumanMessage(content=state["query"]),
    ])

    return {
        "research_result": response.content,
        "steps": state.get("steps", 0) + 1,
    }
