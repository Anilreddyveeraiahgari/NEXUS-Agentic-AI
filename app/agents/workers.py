from app.agents.engine import run_agent
from app.graphs.state import AgentState


def collect_context(state: AgentState) -> str:
    return "\n\n".join(
        f"{key}: {state[key]}"
        for key in (
            "research_result",
            "analysis_result",
            "task_result",
        )
        if state.get(key)
    )


async def execute_worker(
    state: AgentState,
    name: str,
    role: str,
) -> dict:

    answer, calls = await run_agent(
        role=role,
        query=state["query"],
        context=collect_context(state),
    )

    return {
        f"{name}_result": answer,
        "completed_agents": [
            *state.get("completed_agents", []),
            name,
        ],
        "tool_calls": (
            state.get("tool_calls", 0) + calls
        ),
        "steps": state.get("steps", 0) + 1,
    }


async def research_node(state: AgentState) -> dict:
    return await execute_worker(
        state,
        "research",
        "research and knowledge",
    )


async def analysis_node(state: AgentState) -> dict:
    return await execute_worker(
        state,
        "analysis",
        "analytical reasoning and statistics",
    )


async def task_node(state: AgentState) -> dict:
    return await execute_worker(
        state,
        "task",
        "planning and task assistance",
    )
