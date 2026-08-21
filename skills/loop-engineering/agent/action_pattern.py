"""Action Pattern Hook — inject ACT (Action-Check-Terminate) guidance before first tool call.

Aligns with Fable 5's six-step reasoning template and the ACT→OBSERVE→RE-EVALUATE loop.

This module provides ephemeral guidance text that is injected into the system prompt
for the first API call of a turn when the model plans to use tools. It is NOT
persisted to session history.
"""


import re


# Guidance text for different action types
_ACTION_GUIDANCE = {
    "edit_write": (
        "Before editing/writing files:\n"
        "- Read the current content of the file first\n"
        "- After editing, verify the change took effect by re-reading\n"
        "- Do not proceed based on stale reads from before the edit"
    ),
    "run_command": (
        "Before running commands:\n"
        "- Verify prerequisites exist (files, directories, services)\n"
        "- Use small, focused commands — one result tells you if you're on track\n"
        "- After running, check exit code and output before proceeding"
    ),
    "search_find": (
        "Before searching:\n"
        "- Narrow your query scope (specific path, pattern, or context)\n"
        "- After finding results, verify they match your actual need\n"
        "- Don't search the same thing twice without changing the query"
    ),
    "general": (
        "Before executing:\n"
        "- State your goal and what evidence will confirm you're on track\n"
        "- After each tool result, re-evaluate — don't blindly continue\n"
        "- If evidence contradicts your plan, stop and reconsider"
    ),
}


def detect_action_type(tool_names: list[str]) -> str:
    """Classify the primary action type from a list of tool names.

    Supports both low-level tool names (write_file, terminal, read_file)
    and high-level abstract names (edit, write, run, search, read).
    """
    edit_tools = {"write_file", "patch", "browser_type", "browser_click",
                  "edit", "write", "create", "delete", "move", "rename",
                  "add", "remove", "update", "modify", "edit_write",
                  "file_edit", "file_write"}
    run_tools = {"terminal", "execute_code", "browser_press", "browser_scroll",
                 "run", "execute", "build", "deploy", "start", "stop",
                 "restart", "install", "shell", "execute_run"}
    search_tools = {"read_file", "search_files", "web_search", "web_extract",
                    "session_search", "browser_snapshot", "read", "search",
                    "find", "grep", "look"}

    name_set = set(tool_names)
    if name_set & edit_tools:
        return "edit_write"
    if name_set & run_tools:
        return "run_command"
    if name_set & search_tools:
        return "search_find"
    return "general"


def get_guidance(action_type: str) -> str:
    """Get ACT framework guidance for the given action type."""
    return _ACTION_GUIDANCE.get(action_type, _ACTION_GUIDANCE["general"])


def build_act_prefix(tool_names: list[str]) -> str:
    """Build the full ACT prefix text to inject into the system prompt.

    This combines the six-step reasoning template with action-specific guidance.
    """
    action_type = detect_action_type(tool_names)
    specific = get_guidance(action_type)

    prefix = (
        "\n\n[Action Framework]\n"
        "Before executing your first tool in this turn, briefly state:\n"
        "1. Goal: What you're trying to achieve\n"
        "2. Assumptions: What you believe to be true\n"
        "3. Verification: How you'll know you succeeded\n"
        f"\n{specific}\n"
        "After each tool result, re-evaluate. Don't proceed if evidence contradicts your plan."
    )
    return prefix


def should_inject(api_call_count: int, has_tool_calls: bool) -> bool:
    """Determine if ACT guidance should be injected.

    Only inject on the first API call of a turn AND only when the model
    plans to use tools (not for final text responses).
    """
    return api_call_count == 1 and has_tool_calls
