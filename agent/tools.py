"""Simple synchronous tool implementations used by the agent.

These tools are wrapped with `@tool` for compatibility with LangChain, but are
also usable directly in unit tests.
"""

import os
from langchain_core.tools import tool

@tool
def read_file(path: str) -> str:
    """
    Reads the content of a file with line numbers.
    path: Absolute or relative path to the file.
    """
    try:
        if not os.path.exists(path):
            return f"Error: File {path} does not exist."
        with open(path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            return "".join([f"{i+1}: {line}" for i, line in enumerate(lines)])
    except Exception as e:
        return f"Error reading file: {str(e)}"

@tool
def write_file(path: str, content: str) -> str:
    """
    Writes content to a file. Overwrites if exists.
    path: Path to the file.
    content: Full content to write.
    """
    try:
        # Ensure directory exists
        dir_path = os.path.dirname(os.path.abspath(path))
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {str(e)}"

@tool
def list_directory(path: str = ".") -> str:
    """
    Recursively lists directory contents, respecting common ignore patterns.
    """
    ignore_list = {'.git', '.venv', '__pycache__', 'node_modules', '.pytest_cache', '.mypy_cache'}
    try:
        output = []
        for root, dirs, files in os.walk(path):
            # Filter directories in-place to prevent walking into ignored ones
            dirs[:] = [d for d in dirs if d not in ignore_list and not d.startswith('.')]
            
            rel_root = os.path.relpath(root, path)
            if rel_root == ".":
                rel_root = ""
            
            for f in files:
                output.append(os.path.join(rel_root, f))
        return "\n".join(output) if output else "Directory is empty or all files ignored."
    except Exception as e:
        return f"Error listing directory: {str(e)}"

@tool
def run_command(command: str, working_dir: str = ".") -> str:
    """
    Executes a shell command.
    command: The shell command to run.
    working_dir: Directory to execute in.
    """
    import subprocess
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=working_dir,
            capture_output=True,
            text=True,
            timeout=120
        )
        return (
            f"EXIT_CODE: {result.returncode}\n"
            f"STDOUT:\n{result.stdout}\n"
            f"STDERR:\n{result.stderr}"
        )
    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 120 seconds."
    except Exception as e:
        return f"Execution Failed: {str(e)}"

@tool
def grep_search(pattern: str, path: str = ".") -> str:
    """
    Search for a pattern in files within a directory.
    pattern: The text pattern to search for.
    path: Directory to search in.
    """
    try:
        results = []
        ignore_list = {'.git', '.venv', '__pycache__', 'node_modules', '.pytest_cache', '.mypy_cache'}
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in ignore_list and not d.startswith('.')]
            for file in files:
                if file.startswith('.'):
                    continue
                full_path = os.path.join(root, file)
                try:
                    with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                        for i, line in enumerate(f):
                            if pattern in line:
                                results.append(f"{full_path}:{i+1}: {line.strip()}")
                except Exception:
                    # Ignore files that cannot be read (binary, permission errors, etc.)
                    continue
        return "\n".join(results) if results else "No matches found."
    except Exception as e:
        return f"Error during grep: {str(e)}"

def get_tools_sync():
    """
    Returns the list of tools.
    """
    return [read_file, write_file, list_directory, run_command, grep_search]
