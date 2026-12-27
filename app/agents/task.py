from langchain_core.messages import HumanMessage, SystemMessage

from app.graphs.state import AgentState
from app.services.llm import get_llm


def task_node(state: AgentState) -> dict:
    response = get_llm().invoke([
        SystemMessage(content=(
            "You are the NEXUS task agent. "
            "Create practical step-by-step plans. "
            "Do not claim to execute external actions."
        )),
        HumanMessage(content=state["query"]),
    ])

    return {
        "task_result": response.content,
        "steps": state.get("steps", 0) + 1,
    }
