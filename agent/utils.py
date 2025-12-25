"""Utility helpers for the agent.

Keep small, well-tested helpers here (e.g. tool-call detection) to simplify
complex conditionals in the nodes and graph code.
"""
from typing import Any
from langchain_core.messages import AIMessage


def has_tool_calls(message: Any) -> bool:
    """Return True if *message* (typically an AIMessage) contains tool calls.

    This abstracts the common pattern of checking isinstance and attribute
    presence, and makes code easier to read and test.
    """
    if not message:
        return False
    if not isinstance(message, AIMessage):
        return False
    return hasattr(message, "tool_calls") and bool(getattr(message, "tool_calls", None))
