from typing import Literal

from pydantic import BaseModel
from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
)

from app.graphs.state import AgentState
from app.services.llm import get_llm


class RoutingDecision(BaseModel):
    next_agent: Literal[
        "research",
        "analysis",
        "task",
        "finish",
    ]


async def supervisor_node(state: AgentState) -> dict:

    completed = state.get("completed_agents", [])

    if len(completed) >= 3 or state.get("steps", 0) >= 6:
        return {
            "next_agent": "finish",
            "steps": state.get("steps", 0) + 1,
        }

    router = get_llm().with_structured_output(
        RoutingDecision,
        method="json_schema",
    )

    decision = await router.ainvoke([
        SystemMessage(content=(
            "You are the NEXUS supervisor. "
            "Select the next necessary agent. "
            "research: knowledge and explanations. "
            "analysis: comparisons, calculations, statistics. "
            "task: planning and practical instructions. "
            "finish: sufficient findings or simple greeting. "
            "Never select a completed agent again. "
            "Use multiple agents only when needed."
        )),
        HumanMessage(content=(
            f"Request: {state['query']}\n"
            f"Completed agents: {completed}\n"
            f"Research: {state.get('research_result', '')}\n"
            f"Analysis: {state.get('analysis_result', '')}\n"
            f"Task: {state.get('task_result', '')}"
        )),
    ])

    next_agent = decision.next_agent

    if next_agent in completed:
        next_agent = "finish"

    return {
        "next_agent": next_agent,
        "steps": state.get("steps", 0) + 1,
    }


# NEXUS_LIVE_ROUTING

from app.agents.live_tools import requested_live_tool

_original_supervisor_node = supervisor_node


async def supervisor_node(state):
    selected = requested_live_tool(state["query"])

    if selected:
        completed = state.get("completed_agents", [])

        return {
            "next_agent": (
                "finish" if "research" in completed
                else "research"
            ),
            "steps": state.get("steps", 0) + 1,
        }

    return await _original_supervisor_node(state)
