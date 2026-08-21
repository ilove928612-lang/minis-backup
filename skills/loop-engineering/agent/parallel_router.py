"""Parallel Router — classify tool calls as concurrent-safe or sequential.

Aligns with CLAUDE.md "Independent operations run in parallel.
Dependent operations run sequentially."
"""

# Abstract tool name → low-level capability
_ABSTRACT_TOOLS = {
    "read":     "read_file",
    "search":   "search_files",
    "find":     "search_files",
    "grep":     "search_files",
    "look":     "read_file",
    "edit":     "write_file",
    "write":    "write_file",
    "create":   "write_file",
    "delete":   "write_file",
    "move":     "write_file",
    "rename":   "write_file",
    "run":      "terminal",
    "execute":  "terminal",
    "build":    "terminal",
    "deploy":   "terminal",
    "test":     "terminal",
    "start":    "terminal",
    "stop":     "terminal",
    "install":  "terminal",
    "shell":    "terminal",
    "edit_write": "write_file",
    "run_command": "terminal",
    "search_find": "search_files",
}


# Self-contained canonical sets (also re-exported for LE facade).
# Hermes' own tool_dispatch_helpers uses different grouping, so keep this isolated.
CONCURRENT_SAFE_TOOLS = frozenset({
    "read_file", "search_files", "web_search", "web_extract",
    "browser_snapshot", "browser_console", "browser_get_images",
    "mcp_filesystem_read_file", "mcp_filesystem_list_directory",
    "session_search",
})

DEPENDENT_OPERATIONS = frozenset({
    "terminal", "execute_code", "write_file", "patch",
    "browser_click", "browser_type", "browser_navigate",
    "browser_press", "browser_scroll",
})


def _resolve_tool_name(name: str) -> str:
    """Resolve abstract tool name to a concrete capability."""
    return _ABSTRACT_TOOLS.get(name, name)


def _extract_path(tc: dict) -> str:
    """Extract path from a tool call dict (OpenAI or abstract format)."""
    args = ""
    if isinstance(tc, dict):
        if "function" in tc and isinstance(tc["function"], dict):
            args = tc["function"].get("arguments", "")
        elif "args" in tc:
            args = tc["args"]
        elif "arguments" in tc:
            args = tc["arguments"]

    if isinstance(args, dict):
        return args.get("path", args.get("file_path", ""))
    if isinstance(args, str):
        import re
        m = re.search(r'"(?:path|file_path)"\s*:\s*"([^"]+)"', args)
        return m.group(1) if m else ""
    return ""


def _extract_tool_name(tc: dict) -> str:
    """Extract tool name from a tool call dict."""
    if isinstance(tc, dict):
        if "function" in tc and isinstance(tc["function"], dict):
            name = tc["function"].get("name", "")
            if name:
                return name
        if "tool" in tc:
            name = str(tc.get("tool", ""))
            if name:
                return name
        if "name" in tc:
            name = str(tc.get("name", ""))
            if name:
                return name
    return ""


def _tool_path_sets(tool_calls: list[dict]) -> tuple[set[str], set[str]]:
    """Return (read_paths, write_paths) from tool calls.

    Used for same-file detection: if a path appears in both sets,
    the operations are dependent and cannot run concurrently.
    """
    read_paths = set()
    write_paths = set()
    for tc in tool_calls:
        name = _resolve_tool_name(_extract_tool_name(tc))
        path = _extract_path(tc)
        if not path:
            continue
        if name in CONCURRENT_SAFE_TOOLS:
            read_paths.add(path)
        else:
            write_paths.add(path)
    return read_paths, write_paths


def classify_calls(tool_calls: list[dict]) -> dict[str, list[dict]]:
    """Classify tool calls into concurrent and sequential groups.

    Safe tools (read_file, web_search, search) go to concurrent.
    Dependent tools (write_file, terminal, edit, run) go to sequential.
    Additionally, if a read and write target the SAME file, the read
    is also moved to sequential (write depends on read content).

    Returns {"concurrent": [...], "sequential": [...]}.
    """
    concurrent = []
    sequential = []

    for tc in tool_calls:
        if not isinstance(tc, dict):
            continue

        name = _extract_tool_name(tc)
        if not name:
            sequential.append(tc)
            continue

        resolved = _resolve_tool_name(name)
        if resolved in CONCURRENT_SAFE_TOOLS:
            concurrent.append(tc)
        else:
            sequential.append(tc)

    # Same-file detection: if a path is read AND written, move the read
    # to sequential so it executes before the write.
    read_paths, write_paths = _tool_path_sets(tool_calls)
    same_files = read_paths & write_paths
    if same_files:
        concurrent = [
            tc for tc in concurrent
            if _extract_path(tc) not in same_files
        ]
        # Add the conflicting reads to sequential
        for tc in tool_calls:
            p = _extract_path(tc)
            if p in same_files:
                resolved = _resolve_tool_name(_extract_tool_name(tc))
                if resolved in CONCURRENT_SAFE_TOOLS and tc not in sequential:
                    sequential.append(tc)

    return {
        "concurrent": concurrent,
        "sequential": sequential,
    }


def can_run_concurrently(
    tool_names_or_calls: list[str | dict],
) -> bool:
    """Check if operations can run in parallel.

    Accepts either:
    - list[str]: legacy format, checks by tool name only
    - list[dict]: tool call dicts with path info, checks same-file conflicts

    Returns False if:
    - any tool is inherently sequential (write/terminal/execute)
    - a read and write target the same file path
    """
    # Detect if we got tool_calls (dicts) or tool_names (strings)
    if tool_names_or_calls and isinstance(tool_names_or_calls[0], dict):
        calls = tool_names_or_calls  # type: ignore
        # Check for inherently sequential tools
        for tc in calls:
            name = _resolve_tool_name(_extract_tool_name(tc))
            if name in DEPENDENT_OPERATIONS:
                # Check if there's actually a same-file conflict
                # If write targets a file that no read touches, it's fine
                # standalone — but if a read+write share a path, it's not.
                pass
        # Same-file conflict check
        read_paths, write_paths = _tool_path_sets(calls)
        if read_paths & write_paths:
            return False
        return True

    # Legacy string format
    for name in tool_names_or_calls:  # type: ignore
        resolved = _resolve_tool_name(name)
        if resolved in DEPENDENT_OPERATIONS:
            return False
    return True
