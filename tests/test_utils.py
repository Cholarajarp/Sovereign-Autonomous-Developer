from agent.utils import has_tool_calls
from langchain_core.messages import AIMessage


def test_has_tool_calls_no_message():
    assert not has_tool_calls(None)


def test_has_tool_calls_not_ai_message():
    assert not has_tool_calls("string")


def test_has_tool_calls_with_calls():
    msg = AIMessage(content="ok")
    # simulate tool_calls attribute
    msg.tool_calls = [{"name": "run_command", "args": {}}]
    assert has_tool_calls(msg)


def test_has_tool_calls_empty():
    msg = AIMessage(content="no calls")
    msg.tool_calls = []
    assert not has_tool_calls(msg)
