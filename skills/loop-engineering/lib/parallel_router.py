"""Parallel Router — classify tool calls as concurrent-safe or sequential.

Aligns with CLAUDE.md "Independent operations run in parallel.
Dependent operations run sequentially."
"""

from __future__ import annotations

from typing import Any


# Canonical tool classification (standalone, no external dependencies)
CONCURRENT_SAFE_TOOLS = frozenset({
    "read_file",
    "search_files",
    "web_search",
    "web_extract",
    "session_search",
    "browser_snapshot",
    "browser_console",
    "browser_get_images",
    "mcp_filesystem_read_file",
    "mcp_filesystem_read_text_file",
    "mcp_filesystem_read_multiple_files",
    "mcp_filesystem_list_directory",
    "mcp_filesystem_list_directory_with_sizes",
    "mcp_filesystem_directory_tree",
    "mcp_filesystem_get_file_info",
    "mcp_filesystem_search_files",
})

DEPENDENT_OPERATIONS = frozenset({
    "terminal",
    "execute_code",
    "write_file",
    "patch",
    "todo",
    "memory",
    "skill_manage",
    "browser_click",
    "browser_type",
    "browser_press",
    "browser_scroll",
    "browser_navigate",
    "send_message",
    "cronjob",
    "delegate_task",
    "process",
})


def classify_calls(tool_calls: list[dict]) -> dict[str, list[dict]]:
    """Classify tool calls into concurrent and sequential groups.

    Conservative default: if ANY call is a dependent operation, ALL go to
    sequential to avoid race conditions between reads and writes.

    Returns {"concurrent": [...], "sequential": [...]}.
    """
    concurrent = []
    sequential = []

    has_dependent = False

    for tc in tool_calls:
        if not isinstance(tc, dict):
            continue

        func = tc.get("function", {})
        if not isinstance(func, dict):
            continue

        name = func.get("name", "")
        if not name:
            continue

        if name in DEPENDENT_OPERATIONS:
            has_dependent = True
            sequential.append(tc)
        elif name in CONCURRENT_SAFE_TOOLS:
            concurrent.append(tc)
        else:
            # Unknown tool — conservative: treat as sequential
            sequential.append(tc)

    # If any dependent operation exists, move ALL concurrent to sequential
    if has_dependent:
        concurrent.extend(sequential)
        sequential = concurrent
        concurrent = []

    return {
        "concurrent": concurrent,
        "sequential": sequential,
    }


def can_run_concurrently(tool_names: list[str]) -> bool:
    """Quick check: can all these tools run in parallel?"""
    for name in tool_names:
        if name in DEPENDENT_OPERATIONS:
            return False
    return True
