from langchain_core.messages import HumanMessage, SystemMessage

from app.graphs.state import AgentState
from app.services.llm import get_llm


def analysis_node(state: AgentState) -> dict:
    response = get_llm().invoke([
        SystemMessage(content=(
            "You are the NEXUS analysis agent. "
            "Analyze problems, compare alternatives, "
            "identify risks and provide conclusions."
        )),
        HumanMessage(content=state["query"]),
    ])

    return {
        "analysis_result": response.content,
        "steps": state.get("steps", 0) + 1,
    }
