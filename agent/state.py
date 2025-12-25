from typing import Annotated, List, TypedDict, Optional, Dict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

class Task(BaseModel):
    id: int
    title: str
    description: str
    status: str = Field(default="not-started", pattern="^(not-started|in-progress|completed|failed)$")
    dependencies: List[int] = Field(default_factory=list)

class Plan(BaseModel):
    tasks: List[Task]
    current_task_id: Optional[int] = None

class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    plan: Optional[Plan]
    error_logs: List[str]
    modified_files: List[str]
    next_node: str
    permission_granted: bool
    last_tool_call: Optional[Dict]
    execution_logs: List[str]
    diagnostics: Optional[str]
