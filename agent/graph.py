from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

from agent.state import AgentState
from agent.nodes import supervisor_node, coder_node, executor_node, reflector_node
from agent.tools import get_tools_sync

def create_graph():
    # Initialize Memory checkpointer
    memory = MemorySaver()

    # Get tools
    tools = get_tools_sync()
    tool_node = ToolNode(tools)

    # Define the graph with separate tool nodes for coder and executor
    workflow = StateGraph(AgentState)

    # Add all nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("coder", coder_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("reflector", reflector_node)
    workflow.add_node("coder_tools", tool_node)
    workflow.add_node("executor_tools", tool_node)

    # Set entry point
    workflow.set_entry_point("supervisor")

    # Supervisor routing: check if we should end or continue to coder
    def route_supervisor(state: AgentState):
        next_node = state.get("next_node", "coder")
        if next_node == "end":
            return "end"
        return "coder"

    workflow.add_conditional_edges("supervisor", route_supervisor, {
        "coder": "coder",
        "end": END
    })

    # Coder routing: if tool calls exist, go to tools, otherwise executor
    def route_coder(state: AgentState):
        messages = state.get("messages", [])
        if not messages:
            return "executor"
        last_msg = messages[-1]
        # Use the helper to detect tool calls
        from agent.utils import has_tool_calls
        if has_tool_calls(last_msg):
            return "coder_tools"
        return "executor"
    
    workflow.add_conditional_edges("coder", route_coder, {
        "coder_tools": "coder_tools",
        "executor": "executor"
    })

    # After coder tools, go back to coder to process results
    workflow.add_edge("coder_tools", "coder")

    # Executor routing based on next_node set by executor_node
    def route_executor(state: AgentState):
        messages = state.get("messages", [])
        next_node = state.get("next_node", "supervisor")

        # Check if last message has tool calls (executor wants to run command)
        if messages:
            last_msg = messages[-1]
            from agent.utils import has_tool_calls
            if has_tool_calls(last_msg):
                return "executor_tools"

        # Otherwise route based on next_node from executor_node logic
        if next_node == "reflector":
            return "reflector"
        elif next_node == "end":
            return "end"
        return "supervisor"

    workflow.add_conditional_edges("executor", route_executor, {
        "executor_tools": "executor_tools",
        "supervisor": "supervisor",
        "reflector": "reflector",
        "end": END
    })

    # After executor tools, go back to executor to analyze results
    workflow.add_edge("executor_tools", "executor")

    # Reflector always goes back to coder
    workflow.add_edge("reflector", "coder")

    return workflow.compile(
        checkpointer=memory,
        interrupt_before=["coder_tools", "executor_tools"]
    )

graph = create_graph()
