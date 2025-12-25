import uuid
import sys
import traceback
import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

# Load environment variables from .env (if python-dotenv is installed)
try:
    load_dotenv()
except Exception:
    pass

def print_banner():
    print("""
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    🚀 LOCALDEV-ORCHESTRATOR: SOVEREIGN AGENT
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    Architecture: Cyclic Orchestrator-Worker
    Models: Qwen-2.5-Coder (Local via Ollama)
    Interface: Model Context Protocol (MCP)
    Safety: Tiered Permissions (Human-in-the-Loop)
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    Type 'exit' or 'quit' to end the session.
    """)

def check_ollama():
    """Check if Ollama is running and has the required model."""
    # Try to find Ollama in PATH or default locations
    import shutil
    if not shutil.which("ollama"):
        # Check default Windows install location
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        default_path = os.path.join(local_app_data, "Programs", "Ollama")
        if os.path.exists(os.path.join(default_path, "ollama.exe")):
            print(f"⚠️  Ollama found at {default_path} but not in PATH. Adding it...")
            os.environ["PATH"] += os.pathsep + default_path
        else:
            print("❌ Ollama executable not found. Please install it from https://ollama.com/")
            return False

    try:
        import httpx
        # Support custom OLLAMA_BASE_URL env var
        base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        resp = httpx.get(f"{base}/api/tags", timeout=5)
        if resp.status_code == 200:
            models = resp.json().get("models", [])
            model_names = [m.get("name", "") for m in models]
            has_qwen = any("qwen" in m.lower() for m in model_names)
            if not has_qwen:
                print("⚠️  Warning: qwen2.5-coder model not found in Ollama.")
                print("   Please run: ollama pull qwen2.5-coder:7b")
                print("   Or update agent/nodes.py to use a different model.")
            return True
        else:
            print(f"❌ Ollama returned status {resp.status_code} when checking models")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to Ollama at {base}: {e}")
        print("   Please make sure Ollama is running: ollama serve")
        return False

def main():
    print_banner()

    # Load detection for API keys
    if os.environ.get('OLLAMA_API_KEY'):
        print("🔐 OLLAMA_API_KEY detected and will be used for Ollama requests.")
    if os.environ.get('OPENAI_API_KEY'):
        print("🔐 OPENAI_API_KEY detected and available for integrations.")

    # Check Ollama first
    if not check_ollama():
        print("\n⛔ Ollama is required. Exiting.")
        sys.exit(1)

    # Import graph after check (to avoid slow import if Ollama is down)
    try:
        from agent.graph import graph
    except Exception as e:
        print(f"❌ Failed to initialize agent graph: {e}")
        traceback.print_exc()
        sys.exit(1)

    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    print(f"Session ID: {thread_id[:8]}...")

    while True:
        try:
            user_input = input("\nUser > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit"]:
                print("Goodbye!")
                break

            # Initial state for a new request
            initial_state = {
                "messages": [HumanMessage(content=user_input)],
                "plan": None,
                "error_logs": [],
                "modified_files": [],
                "next_node": "supervisor",
                "permission_granted": False,
                "execution_logs": [],
                "diagnostics": None,
                "last_tool_call": None
            }

            print("\n🔄 Processing your request...")

            # Stream events from the graph
            for event in graph.stream(initial_state, config, stream_mode="values"):
                # Check if we are at an interrupt point
                state = graph.get_state(config)
                if state.next:
                    # We are interrupted before tool execution
                    messages = state.values.get("messages", [])
                    if messages:
                        last_msg = messages[-1]
                        if isinstance(last_msg, AIMessage) and hasattr(last_msg, 'tool_calls') and last_msg.tool_calls:
                            print("\n⚠️  PENDING TOOL CALLS (Human-in-the-Loop):")
                            for tc in last_msg.tool_calls:
                                tool_name = tc.get('name', 'unknown')
                                tool_args = tc.get('args', {})
                                print(f"   🔧 {tool_name}")
                                for k, v in tool_args.items():
                                    # Truncate long values
                                    v_str = str(v)
                                    if len(v_str) > 100:
                                        v_str = v_str[:100] + "..."
                                    print(f"      {k}: {v_str}")

                            choice = input("\nApprove? [y]es / [n]o / [s]kip: ").lower().strip()
                            if choice in ['y', 'yes', '']:
                                graph.update_state(config, {"permission_granted": True})
                                # Resume execution
                                for inner_event in graph.stream(None, config, stream_mode="values"):
                                    process_event(inner_event)
                            elif choice in ['n', 'no']:
                                print("🛑 Execution aborted by user.")
                                break
                            else:
                                print("⏭️ Skipping tool execution.")
                                break

                # Process and display the event
                process_event(event)

        except KeyboardInterrupt:
            print("\n\n⚡ Interrupted. Type 'exit' to quit or continue with a new request.")
        except Exception as e:
            print(f"\n❌ Error: {e}")
            traceback.print_exc()

def process_event(event):
    """Process and display graph events."""
    if "messages" in event and event["messages"]:
        last_msg = event["messages"][-1]

        if isinstance(last_msg, AIMessage):
            content = last_msg.content if last_msg.content else ""

            # Handle thinking blocks
            if "<thinking>" in content:
                thinking = content.split("</thinking>")[0].replace("<thinking>", "").strip()
                print(f"\n💭 [Thinking]\n{thinking}")
                # Also print the rest if any
                if "</thinking>" in content:
                    rest = content.split("</thinking>")[1].strip()
                    if rest:
                        print(f"\n🤖 [Agent]\n{rest}")
            elif hasattr(last_msg, 'tool_calls') and last_msg.tool_calls:
                # Tool calls are handled by interrupt logic
                pass
            elif content:
                print(f"\n🤖 [Agent]\n{content}")

        elif isinstance(last_msg, ToolMessage):
            content = last_msg.content
            # Truncate long tool outputs
            if len(content) > 500:
                content = content[:500] + "\n... (truncated)"
            print(f"\n🔧 [Tool Result]\n{content}")

    # Show plan updates
    if "plan" in event and event["plan"]:
        plan = event["plan"]
        if hasattr(plan, 'tasks'):
            completed = sum(1 for t in plan.tasks if t.status == "completed")
            total = len(plan.tasks)
            print(f"\n📋 [Plan] Progress: {completed}/{total} tasks completed")

if __name__ == "__main__":
    main()
