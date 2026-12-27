import asyncio
from time import perf_counter

from app.graphs.workflow import graph
from app.core.config import settings


async def main():

    print("NEXUS-Agentic-AI")
    print("Advanced Multi-Agent Workflow")

    query = input("\nEnter your request: ").strip()

    if not query:
        return

    start = perf_counter()

    async for update in graph.astream(
        {
            "query": query,
            "messages": [],
            "steps": 0,
            "completed_agents": [],
            "tool_calls": 0,
        },
        config={
            "recursion_limit": settings.max_agent_steps
        },
        stream_mode="updates",
    ):

        for node, result in update.items():

            print(f"\nCompleted: {node}", flush=True)

            if "next_agent" in result:
                print(
                    "Next agent:",
                    result["next_agent"],
                    flush=True,
                )

            if "completed_agents" in result:
                print(
                    "Agents used:",
                    result["completed_agents"],
                )

            if "tool_calls" in result:
                print(
                    "MCP tool calls:",
                    result["tool_calls"],
                )

            if "final_answer" in result:
                print("\nFinal answer:")
                print(result["final_answer"])

    print(
        f"\nTotal time: "
        f"{perf_counter() - start:.2f} seconds"
    )


if __name__ == "__main__":
    asyncio.run(main())
