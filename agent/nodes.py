"""Agent node implementations (supervisor, coder, executor, reflector).

These are intentionally small; complex helpers are in `agent.utils` to keep
nodes easy to read and test.
"""

import logging
import json
import os
from typing import List, Dict, Any
from langchain_core.messages import SystemMessage, BaseMessage, ToolMessage
from langchain_ollama import ChatOllama
from agent.state import AgentState, Plan
from agent.tools import get_tools_sync

# Model configuration - can be overridden via environment variable
# Use smaller models by default for better compatibility
MODEL_NAME = os.environ.get("OLLAMA_MODEL", "llama2:7b")
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")

# Support optional API key for Ollama (used for private/hosted instances)
OLLAMA_API_KEY = os.environ.get("OLLAMA_API_KEY")
_HTTP_HEADERS = {"Authorization": f"Bearer {OLLAMA_API_KEY}"} if OLLAMA_API_KEY else None


# Validate configured model against Ollama; auto-fallback to an available model if needed
try:
    import httpx
    try:
        resp = httpx.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5, headers=_HTTP_HEADERS)
        if resp.status_code == 200:
            available = [m.get('name','') for m in resp.json().get('models', [])]
            if MODEL_NAME not in available:
                # Prefer a qwen model if available
                fallback = next((m for m in available if 'qwen' in m.lower()), None)
                if not fallback:
                    fallback = available[0] if available else MODEL_NAME
                logging.warning("Requested model '%s' not found in Ollama. Falling back to '%s'", MODEL_NAME, fallback)
                MODEL_NAME = fallback
        else:
            logging.warning("Ollama returned status %s when listing models. Proceeding with '%s'", resp.status_code, MODEL_NAME)
    except Exception as e:
        logging.warning("Could not query Ollama to validate models: %s. Proceeding with '%s'", e, MODEL_NAME)
except Exception:
    # httpx might not be installed in some environments; skip validation
    pass

logging.getLogger(__name__).debug("Using Ollama model: %s", MODEL_NAME)

# Initialize LLMs (pass headers to ChatOllama when supported)
chat_kwargs = {"model": MODEL_NAME, "base_url": OLLAMA_BASE_URL}
if _HTTP_HEADERS:
    # Many HTTP clients expect headers as a dict named 'headers' — try passing them
    chat_kwargs["headers"] = _HTTP_HEADERS

try:
    planner_llm = ChatOllama(**{**chat_kwargs, "format": "json"})
    coder_llm = ChatOllama(**chat_kwargs)
except TypeError:
    # Fall back to the simple constructor in case the 'headers' kwarg isn't supported
    planner_llm = ChatOllama(model=MODEL_NAME, base_url=OLLAMA_BASE_URL, format="json")
    coder_llm = ChatOllama(model=MODEL_NAME, base_url=OLLAMA_BASE_URL) 

tools = get_tools_sync()
coder_llm_with_tools = coder_llm.bind_tools(tools)

# Small module docstring and logger for diagnostics
"""Agent node implementations (supervisor, coder, executor, reflector).

These are intentionally small; complex helpers are in `agent.utils` to keep
nodes easy to read and test.
"""

logger = logging.getLogger(__name__)

def context_pruner(state: AgentState) -> List[BaseMessage]:
    messages = state["messages"]
    if len(messages) > 10:
        to_summarize = messages[1:-5]
        summary_content = "Previous conversation summary: " + " | ".join([
            f"{m.type}: {m.content[:50]}..." for m in to_summarize
        ])
        summary_msg = SystemMessage(content=summary_content)
        return [messages[0], summary_msg] + messages[-5:]
    return messages

def supervisor_node(state: AgentState) -> Dict[str, Any]:
    messages = context_pruner(state)
    
    system_prompt = """
    <role>Principal AI Systems Architect & Supervisor</role>
    <objective>Analyze the user request and decompose it into a structured plan of sub-tasks.</objective>
    <instructions>
    1. Survey the codebase if necessary using tools.
    2. Create a dependency-aware plan.
    3. Output ONLY a JSON object matching the Plan schema.
    </instructions>
    <plan_schema>
    {
        "tasks": [{"id": 1, "title": "...", "description": "...", "dependencies": []}],
        "current_task_id": 1
    }
    </plan_schema>
    """
    
    if not state.get("plan"):
        response = planner_llm.invoke([SystemMessage(content=system_prompt)] + messages)
        try:
            # Response content may already be structured (list/dict) or a JSON string.
            if isinstance(response.content, str):
                plan_data = json.loads(response.content)
            else:
                plan_data = response.content
            plan = Plan(**plan_data)
            return {"plan": plan, "next_node": "coder"}
        except Exception as e:
            logging.exception("Planning failed when parsing LLM response")
            return {"error_logs": [f"Planning failed: {str(e)}"], "next_node": "end"}
    
    plan = state["plan"]
    unfinished = [t for t in plan.tasks if t.status not in ["completed", "failed"]]
    if not unfinished:
        return {"next_node": "end"}
    
    plan.current_task_id = unfinished[0].id
    return {"plan": plan, "next_node": "coder"}

def coder_node(state: AgentState) -> Dict[str, Any]:
    messages = context_pruner(state)
    plan = state["plan"]
    current_task = next(t for t in plan.tasks if t.id == plan.current_task_id)
    
    system_prompt = f"""
    <role>Senior Software Engineer (Coder)</role>
    <task_context>
    Current Task: {current_task.title}
    Description: {current_task.description}
    </task_context>
    <instructions>
    1. Output a <thinking> block explaining your approach.
    2. Use MCP tools to implement the task.
    3. If you need to edit a file, use write_file with the FULL content.
    4. Do NOT hallucinate tool outputs.
    </instructions>
    """
    
    response = coder_llm_with_tools.invoke([SystemMessage(content=system_prompt)] + messages)
    return {"messages": [response], "next_node": "executor"}

def executor_node(state: AgentState) -> Dict[str, Any]:
    messages = context_pruner(state)
    raw_messages = state["messages"]

    # Check if the last message is a ToolMessage (we just came back from tool execution)
    if raw_messages and isinstance(raw_messages[-1], ToolMessage):
        output = raw_messages[-1].content
        if "EXIT_CODE: 0" in output or "Successfully" in output:
            # Success - mark current task as completed and go back to supervisor
            plan = state.get("plan")
            if plan:
                for task in plan.tasks:
                    if task.id == plan.current_task_id:
                        task.status = "completed"
                        break
            return {"plan": plan, "next_node": "supervisor", "execution_logs": [output]}
        else:
            # Failure - go to reflector
            return {"next_node": "reflector", "error_logs": [output]}

    # First time entering executor, or re-entering after reflection
    # We need to decide what to run
    system_prompt = """
    <role>Quality Assurance Engineer (Executor)</role>
    <instructions>
    1. Analyze the modified files and current task.
    2. Generate a command to verify the changes (e.g., pytest, python -m unittest, ruff check).
    3. Use the 'run_command' tool.
    4. If no verification is needed (e.g. documentation update), say "Verification skipped".
    </instructions>
    """

    last_msg = raw_messages[-1] if raw_messages else None

    from agent.utils import has_tool_calls
    if not has_tool_calls(last_msg):
        plan = state.get("plan")
        if plan:
            for task in plan.tasks:
                if task.id == plan.current_task_id:
                    task.status = "completed"
                    break
        return {"plan": plan, "next_node": "supervisor", "messages": [last_msg]}

    response = coder_llm_with_tools.invoke([SystemMessage(content=system_prompt)] + messages)

    # Check if response wants to skip verification
    str_content = str(response.content).lower()
    if "verification skipped" in str_content or "skip" in str_content:
        plan = state.get("plan")
        if plan:
            for task in plan.tasks:
                if task.id == plan.current_task_id:
                    task.status = "completed"
                    break
        return {"plan": plan, "messages": [response], "next_node": "supervisor"}

    return {"messages": [response], "next_node": "executor_tools"}

def reflector_node(state: AgentState) -> Dict[str, Any]:
    errors = state["error_logs"]
    diagnostics = state.get("diagnostics", "No diagnostics provided.")
    
    system_prompt = f"""
    <role>Expert Debugger</role>
    <error_log>
    {errors[-1] if errors else "Unknown error"}
    </error_log>
    <diagnostics>
    {diagnostics}
    </diagnostics>
    <instructions>
    1. Analyze the failure.
    2. Provide a remediation strategy in a <remediation> block.
    3. Do NOT write code.
    </instructions>
    """
    
    response = coder_llm.invoke([SystemMessage(content=system_prompt)])
    return {"messages": [response], "next_node": "coder"}
