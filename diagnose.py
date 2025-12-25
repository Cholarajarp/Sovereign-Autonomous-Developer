import sys
import os
import shutil
import httpx
import pydantic

def diagnose():
    results = []
    results.append(f"Python version: {sys.version}")
    results.append(f"Pydantic version: {pydantic.VERSION}")

    ollama_in_path = shutil.which("ollama")
    results.append(f"Ollama in PATH: {ollama_in_path}")

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    default_path = os.path.join(local_app_data, "Programs", "Ollama", "ollama.exe")
    results.append(f"Ollama at default path ({default_path}): {os.path.exists(default_path)}")

    try:
        resp = httpx.get("http://localhost:11434/api/tags", timeout=2.0)
        results.append(f"Ollama server status: {resp.status_code}")
    except Exception as e:
        results.append(f"Ollama server check failed: {e}")

    with open("diagnosis.txt", "w") as f:
        f.write("\n".join(results))

if __name__ == "__main__":
    diagnose()

