"""Parallel Router — classify tool calls as concurrent-safe or sequential.

Aligns with CLAUDE.md "Independent operations run in parallel.
Dependent operations run sequentially."
"""

from __future__ import annotations

from typing import Any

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
