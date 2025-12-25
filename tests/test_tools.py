from agent.tools import read_file, write_file, list_directory, grep_search


def call_tool(tool_obj, *args, **kwargs):
    # Support raw functions or LangChain StructuredTool objects
    if callable(tool_obj):
        return tool_obj(*args, **kwargs)
    if hasattr(tool_obj, "func"):
        return tool_obj.func(*args, **kwargs)
    if hasattr(tool_obj, "run"):
        return tool_obj.run(*args, **kwargs)
    raise TypeError("Unsupported tool object")


def test_write_and_read_file(tmp_path):
    p = tmp_path / "hello.txt"
    content = "Line1\nLine2\n"
    res = call_tool(write_file, str(p), content)
    assert "Successfully wrote" in res

    out = call_tool(read_file, str(p))
    assert "Line1" in out
    assert "1: Line1" in out


def test_list_directory(tmp_path):
    d = tmp_path / "sub"
    d.mkdir()
    f = d / "a.txt"
    f.write_text("abc")
    out = call_tool(list_directory, str(tmp_path))
    assert "a.txt" in out


def test_grep_search(tmp_path):
    f = tmp_path / "search.txt"
    f.write_text("find_me\nnope\nfind_me too")
    out = call_tool(grep_search, "find_me", str(tmp_path))
    assert "find_me" in out
    assert ":1:" in out or ":3:" in out
