# Sovereign Autonomous Developer

A local, autonomous coding agent that runs on your machine using open models (e.g., Qwen, DeepSeek) via Ollama. Designed for secure, offline-first development and iterative code generation using a Plan → Code → Execute → Debug cycle.

## 🚀 Features

- **CLI-first & Local**: Run the agent from your terminal (`main.py` / `run_agent.py`). The repository no longer ships a web frontend.
- **Model Agnostic**: Uses Ollama-hosted models — pick one that fits your hardware (7B, 14B, 32B, etc.).
- **API Keys / Hosted Fallbacks**: Supports environment-provided API keys for private Ollama instances or hosted services (e.g., OpenAI).
- **Cyclic Architecture**: Implements a "Plan → Code → Execute → Debug" loop with LangGraph.
- **MCP Tools**: Safe, sandboxed tools for file I/O and shell execution.
- **Fail-Safe (Human-in-the-loop)**: High-risk operations (file overwrites, shell commands) require explicit approval.

## 🛠️ Prerequisites

1. **Python 3.10+**
2. **Ollama** installed and running: https://ollama.com/

---

## 📦 Installation

1. Clone the repository:

```bash
git clone <repo-url>
cd AI-Coding-Agent
```

2. Create and activate a virtual environment (recommended):

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Pull or prepare an Ollama model suitable for your hardware. Example (recommended lightweight):

```bash
ollama pull qwen2.5-coder:7b
# For higher quality (more VRAM):
# ollama pull qwen2.5-coder:14b
# ollama pull qwen2.5-coder:32b
```

5. Start Ollama:

```bash
ollama serve
```

---

## ▶️ Quick test & usage

- Run a short self-test that lists files and exercises the graph:

```bash
python run_agent.py
```

- Start the interactive CLI:

```bash
python main.py
```

---

## ⚙️ Configuration

### Environment variables

Use environment variables or a `.env` file to configure behavior and credentials.

Examples (Windows PowerShell/CMD):

```bash
set OLLAMA_MODEL=qwen2.5-coder:14b
set OLLAMA_BASE_URL=http://localhost:11434
set OLLAMA_API_KEY=your_key_here   # optional for private/hosted Ollama
set OPENAI_API_KEY=your_key_here   # optional hosted fallback
```

Examples (Linux / macOS):

```bash
export OLLAMA_MODEL=qwen2.5-coder:14b
export OLLAMA_BASE_URL=http://localhost:11434
export OLLAMA_API_KEY=your_key_here
export OPENAI_API_KEY=your_key_here
```

### .env support

Main scripts (`main.py`, `run_agent.py`) will automatically load `.env` if `python-dotenv` is installed. Example `.env`:

```
OLLAMA_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
OLLAMA_MODEL=qwen2.5-coder:7b
OLLAMA_BASE_URL=http://localhost:11434
```

Security: **never** commit `.env` or secrets to version control. A `.gitignore` is included that excludes `.env` and other local artifacts.

### How API keys are used

- `OLLAMA_API_KEY`: sent as a Bearer token to Ollama when contacting the local or hosted server.
- `OPENAI_API_KEY` (optional): can be used to configure a hosted fallback if you want to offload model execution.

---

## Model selection & local performance 💡

Choose models based on your hardware:

- **Low-resource (CPU-only / limited RAM):** use small models (7B) for compatibility.
- **Mid-range GPUs:** 14B models balance quality and resource usage.
- **High-end GPUs / servers:** 32B+ or cloud-hosted models give the best results.

Trade-offs: larger models produce better code and reduce the iteration count but require more VRAM/CPU. If your machine cannot host larger models, use a hosted API or a quantized model optimized for your device.

Tip: pull a few candidate models and benchmark them locally with `ollama pull` to determine the best fit for speed and quality.

---

## 🛡️ Safety (Human-in-the-Loop)

The agent enforces **Tiered Permissions**:

| Tier | Operations | Approval |
|------|-----------|----------|
| 1 | `read_file`, `list_directory`, `grep_search` | Auto-approved |
| 2 | `write_file` (new files) | **Requires approval** |
| 3 | `run_command`, file overwrites | **Requires approval** |

When the agent requests a Tier 2/3 operation, you will be prompted to approve or reject the action.

---

## 📁 Project structure

```
AI-Coding-Agent/
├── main.py              # Interactive CLI entry point
├── run_agent.py         # Quick self-test runner
├── diagnose.py          # Diagnostics & helper utilities
├── requirements.txt     # Python dependencies
├── tags.json            # Model tag cache
├── checkpoints.db       # Local checkpoint database (optional)
├── agent/               # Core agent implementation
│   ├── graph.py         # LangGraph workflow definition
│   ├── nodes.py         # Agent nodes (supervisor, coder, executor, reflector)
│   ├── state.py         # Pydantic state models
│   └── tools.py         # MCP-style tool implementations (file I/O, shell)
└── .gitignore           # Excludes .env, artifacts, and IDE files
```

Notes:
- The Streamlit web UI was removed; the repository is CLI-first. You can add your own frontend if needed.

---

## Development tips

- Use `python-dotenv` to manage local variables during development (`pip install python-dotenv`).
- Keep `.env` local and out of source control.
- If integrating hosted services, prefer environment-provided keys and short-lived tokens where possible.

---

## Contributing

Feel free to open issues or PRs. If you add a web UI or other integration, document the steps and required env vars in this README.

---

## License

(Include your license here)

