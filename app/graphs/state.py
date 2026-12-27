from typing import Annotated, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]

    query: str

    next_agent: Literal[
        "research",
        "analysis",
        "task",
        "finish",
    ]

    research_result: str
    analysis_result: str
    task_result: str

    completed_agents: list[str]
    tool_calls: int

    final_answer: str
    steps: int
    error: str
