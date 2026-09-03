"""Intent Layer — extract and inject user intent to reduce scope creep.

Aligns with Fable 5 R2 (provide intent/motivation) and CLAUDE.md
"state goal and boundaries up front."

Uses lightweight regex + keyword matching — no external API calls.
If intent cannot be extracted, silently degrades (returns None).
"""

from __future__ import annotations

import re
from typing import Optional


# Greeting/filler prefixes to strip first
_GREETINGS = re.compile(
    r'^(?:'
    r'(?:你好|嗨|hey|hello|hi|yo|哈喽)\s*[,.，。！!]*\s*'
    r')',
    re.IGNORECASE,
)

# Prefix verbs that introduce the real task (strip these)
_PREFIX_VERBS = re.compile(
    r'^(?:'
    # Chinese: 查看/检查/看看/研究/调研/了解/测试/运行/执行/处理
    r'(?:查看|检查|看看|看一下|研究|调研|了解|测试|运行|执行|处理|看下|看下|查看下)\s*'
    r'|'
    # Chinese request: 帮我/帮我把
    r'帮我[们]?\s*(?:把)?\s*'
    r'|'
    # English: check/view/look at/look for/look into/review/test/run/execute/process/analyze/investigate
    r'(?:check|view|look\s+(?:at|for|into)|review|test|run|execute|process|investigate)\s*'
    r')',
    re.IGNORECASE,
)

# Action verbs that anchor the start of the intent
_ACTION_VERBS = [
    # Chinese action verbs (sorted longest-first for greedy match)
    "修复", "修好", "改正", "修改", "改动", "变更", "调整", "重构", "重做",
    "添加", "加", "添", "删除", "删", "除", "去掉", "移除", "清除",
    "写", "写作", "创建", "新建", "建", "构建",
    "实现", "实", "做", "搞", "整", "弄",
    "搜索", "搜", "查找", "找", "列出",
    "生成", "设计", "规划", "安排",
    "优化", "改善",
    "调试", "部署", "监控",
    "启动", "开", "停止", "停", "关闭", "关",
    "分析", "审查",
    # English action verbs
    "fix", "change", "modify", "update", "add", "remove", "delete",
    "create", "build", "implement", "refactor", "analyze", "review",
    "check", "verify", "test", "deploy", "optimize", "search", "find",
    "list", "generate", "design", "plan", "schedule", "monitor",
    "start", "stop", "restart", "install", "setup", "configure",
    "run", "execute", "make", "do", "try",
]

# Verbs that should NOT be stripped — they ARE the intent
_KEEP_VERBS = {
    "run", "start", "stop", "install", "setup", "configure",
    "deploy", "execute", "build", "make", "do", "try",
}


def _clean_intent(text: str) -> Optional[str]:
    """Clean and validate an extracted intent string."""
    if not text:
        return None
    text = text.strip()
    text = re.sub(r'[.。!！?？\s]+$', '', text)
    text = re.sub(r'^(那个|这个|一些)\s*', '', text)
    # Truncate long intents instead of silently dropping them
    if len(text) < 3:
        return None
    if len(text) > 150:
        text = text[:147] + "..."
    return text


def extract_intent(user_message: str) -> Optional[str]:
    """Extract a one-line intent description from the user message.

    Strategy:
    1. Strip greetings ("你好，", "hey", etc.)
    2. Strip prefix verbs ("查看", "帮我", "check", etc.)
    3. Find the first action verb to anchor the start
    4. Return everything from that anchor to end of first line/sentence

    Returns None if no meaningful intent can be extracted.
    """
    if not user_message or len(user_message.strip()) < 3:
        return None

    text = user_message.strip()

    # Step 1: Strip greetings
    core = _GREETINGS.sub('', text)
    if not core or len(core.strip()) < 3:
        return None

    # Step 2: Strip prefix verbs
    core = _PREFIX_VERBS.sub('', core)
    if not core or len(core.strip()) < 3:
        return None

    # Step 3: Check if core contains only filler/noise
    core = re.sub(r'^(嗯|好|行|可以|好的|OK|ok)\s*,?\s*', '', core, flags=re.IGNORECASE)
    if not core or len(core.strip()) < 3:
        return None

    # Step 4: Find the first action verb in the core text
    best_start = len(core)
    
    for verb in _ACTION_VERBS:
        idx = core.lower().find(verb.lower())
        if idx >= 0 and idx < best_start:
            # Verify word boundary: next char should be space/punctuation/end or it's a CJK char
            end_idx = idx + len(verb)
            if end_idx >= len(core) or core[end_idx:end_idx+1] in (' ', '\t', '\n', ',', '，', '.', '。', '!', '！', '?', '？'):
                best_start = idx

    if best_start < len(core):
        intent = core[best_start:].strip()
    else:
        # No clear action verb found — use the whole core
        # But reject pure questions
        if re.match(r'^(how|what|when|where|why|who|is|are|do|does|can|could|would)', core, re.IGNORECASE):
            return None
        intent = core.strip()

    return _clean_intent(intent)


def inject_into_system_prompt(system_prompt: str, intent: str) -> str:
    """Append intent to the system prompt for this turn.

    The intent block is ephemeral — added to the in-memory prompt
    but never persisted to session history.
    """
    block = (
        f"\n\n[Current Task]\n"
        f"Intent: {intent}\n"
        f"Boundary: Do exactly what is asked. Do not add features or improvements beyond the scope.\n"
    )
    return system_prompt + block


def should_activate(api_call_count: int, has_tool_calls: bool = False) -> bool:
    """Only activate on the first API call of a new turn."""
    return api_call_count == 1


# ---------------------------------------------------------------------------
# Hard constraint: enforce that tool calls match the extracted intent
# ---------------------------------------------------------------------------

# Keywords that indicate scope creep — tools or operations unrelated to the core task
_SCOPE_CREEP_INDICATORS = frozenset({
    # Refactoring / optimization (not in original request)
    "refactor", "optimize", "improve", "clean up", "modernize", "upgrade",
    "重构", "优化", "改善", "清理", "现代化", "升级",
    # Feature additions (not in original request)
    "add feature", "new feature", "implement", "build", "create",
    "添加功能", "新功能", "实现", "构建", "创建",
    # Documentation / tests (unless explicitly requested)
    "write doc", "add test", "update readme", "generate docs",
    "写文档", "加测试", "更新说明", "生成文档",
})


def _extract_action_keywords(intent: str) -> set[str]:
    """Extract the core action keywords from an intent string."""
    words = set()
    for word in re.findall(r'[\w一-鿿]+', intent.lower()):
        if len(word) >= 2:
            words.add(word)
    return words


def enforce_intent(
    intent: str,
    tool_calls: list[dict],
) -> Optional[str]:
    """Check if tool calls match the extracted intent.

    Returns a correction message if deviation is detected, or None if aligned.

    This is a HARD constraint: when it returns a non-empty string, the caller
    MUST inject it into the system prompt before the next API call.

    Strategy:
    1. Extract action keywords from intent
    2. Check if tool calls operate on files/paths related to those keywords
    3. Flag any tool that operates on completely unrelated paths
    4. Return correction text if misalignment detected
    """
    if not intent or not tool_calls:
        return None

    intent_keywords = _extract_action_keywords(intent)
    if not intent_keywords:
        return None

    corrections = []

    for tc in tool_calls:
        if not isinstance(tc, dict):
            continue

        func = tc.get("function", {})
        if not isinstance(func, dict):
            continue

        tool_name = func.get("name", "")
        args_str = func.get("arguments", "")

        # Check ALL tools for scope creep indicators (not just write/execute)
        args_lower = args_str.lower() if isinstance(args_str, str) else str(args_str).lower()
        for indicator in _SCOPE_CREEP_INDICATORS:
            if indicator in args_lower:
                corrections.append(f"Tool '{tool_name}' contains scope-creep indicator '{indicator}'. Stick to: {intent}")
                break

        # Extract file path from arguments for path-based checks
        path = ""
        if isinstance(args_str, str):
            m = re.search(r'(?:path|file_path)\s*[:=]\s*["\']([^"\']+)["\']', args_str)
            if m:
                path = m.group(1).lower()
        elif isinstance(args_str, dict):
            path = args_str.get("path", args_str.get("file_path", "")).lower()

        if not path:
            continue

        # Check if the target path is completely unrelated to intent
        # (heuristic: if the path contains none of the intent keywords and the
        # tool is a write/execute operation, flag it as potential scope creep)
        if tool_name in {"write_file", "patch", "terminal", "execute_code"}:
            has_relevant_path = any(kw in path for kw in intent_keywords if len(kw) >= 3)
            if not has_relevant_path and len(path) > 5:
                # The tool is writing/executing on a path unrelated to the intent
                # This could be scope creep — but don't be too aggressive for
                # common system paths
                if not any(x in path for x in ["/tmp", "/var", "/usr", "node_modules", ".git", "venv"]):
                    corrections.append(
                        f"Tool '{tool_name}' targets '{path}' which appears unrelated "
                        f"to intent '{intent}'. Verify this is within scope."
                    )

    if corrections:
        return (
            "\n\n[SCOPE ENFORCEMENT]\n"
            + "\n".join(f"- {c}" for c in corrections)
            + "\nStop all operations outside the stated intent.\n"
        )

    return None
