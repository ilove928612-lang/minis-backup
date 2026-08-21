"""Intent Layer — extract and inject user intent to reduce scope creep.

Aligns with Fable 5 R2 (provide intent/motivation) and CLAUDE.md
"state goal and boundaries up front."

Strategy:
  1. Strip greetings and filler prefixes
  2. Reject pure questions and bare commands
  3. Extract the core intent phrase (first line after prefix cleanup)
  4. Inject into system prompt for scope enforcement
"""

import re
from typing import Optional


# ---------------------------------------------------------------------------
# Prefix patterns to strip (noise, NOT the intent itself)
# ---------------------------------------------------------------------------

# Greetings
_GREETINGS = re.compile(
    r'^(?:你好|嗨|hey|hello|hi|yo|哈喽)\s*[,.，。！!]*\s*',
    re.IGNORECASE,
)

# Filler/request prefixes that introduce the task
_FILLERS = re.compile(
    r'^(?:'
    # Chinese polite/request prefixes
    r'(?:请)\s*'
    r'(?:帮我[们]?\s*(?:把)?)?'
    r'|帮我[们]?\s*(?:把)?\s*'
    r'|你看一下\s*'
    r'|你看看\s*'
    r'|'
    # Chinese question words (NOT intents)
    r'(?:怎么|如何|为什么|什么|哪里|什么时候|谁|是不是|有没有|能不能|好不好|怎样)\s*'
    r'|'
    # Chinese filler/interrogative
    r'(?:一下\s*|嗯|好|行|可以|好的)\s*[,，.。\s]*'
    r'|'
    # English intro noise (NOT action verbs)
    r'(?:can you\s+|could you\s+|would you\s+|please\s+|i want to\s+|i need to\s+|let me\s+|lets?\s+)'
    r')',
    re.IGNORECASE,
)

# Chinese noise prefixes to strip iteratively (NOT action verbs)
_CJK_NOISE = ['怎么', '如何', '为什么', '什么', '哪里', '什么时候', '谁',
              '是不是', '有没有', '能不能', '好不好', '怎样']

# ---------------------------------------------------------------------------
# Bare command detection
# ---------------------------------------------------------------------------

_BARE_COMMAND_RE = re.compile(
    r'^'
    r'(?:'
    # [tool] [command] patterns: "npm install", "git commit", "python -c ..."
    r'[\w\-\.]+\s+(?:install|run|test|build|deploy|start|stop|restart|compile|clean|format|commit|push|pull|clone|init|status|log|diff|merge|rebase|checkout|add|rm|mv|cp)\b'
    r'|'
    # Single action verbs with no object: "fix", "test", "build"
    r'^(?:fix|change|modify|update|add|remove|delete|create|build|implement|refactor|analyze|review|verify|debug|deploy|optimize|search|find|list|generate|design|plan|schedule|monitor|install|setup|configure|make|try|test|run|execute|start|stop|restart|open|close|copy|move|rename)\s*$'
    r')',
    re.IGNORECASE,
)

_GENERIC_VERB_NOISE = re.compile(
    r'^'
    r'(?:'
    # [generic_verb] [determiner?] [generic_noun]  e.g. "run test", "start server"
    r'(?:run|test|build|deploy|start|stop|restart|install|setup|configure|clean|format)'
    r'\s+(?:the|a|an|this|that|these|those)?\s*'
    r'(?:test[s]?|server|service|app|application|project|package|script|code|file[s]?|program|database|db)\s*$'
    r')',
    re.IGNORECASE,
)

_CJK_BARE_VERBS = ('安装', '运行', '执行', '处理', '查看', '检查', '看看', '研究',
                   '调研', '了解', '测试', '调试', '部署', '监控',
                   '启动', '停止', '关闭', '分析', '审查')


def _is_bare_command(text: str) -> bool:
    """True if text is a command with no meaningful intent."""
    if _BARE_COMMAND_RE.match(text):
        return True
    if _GENERIC_VERB_NOISE.match(text):
        return True
    # CJK: short verb + very short object
    for v in _CJK_BARE_VERBS:
        if text.startswith(v) and len(text[len(v):].strip()) < 4:
            return True
    # Generic CJK commands with generic short objects
    if re.match(r'^(安装|运行|测试|部署|启动|停止|关闭|分析|审查)\s*[\u4e00-\u9fff]{1,3}\s*$', text):
        return True
    return False


# ---------------------------------------------------------------------------
# Question detection
# ---------------------------------------------------------------------------

_Q_RE = re.compile(
    r'^(?:'
    r'how|what|when|where|why|who|is|are|do|does|can|could|would|should'
    r')',
    re.IGNORECASE,
)
_Q_CJK_RE = re.compile(
    r'^(?:怎么|如何|为什么|什么|哪里|什么时候|谁|是不是|有没有|能不能|好不好|怎样)'
)
_COMPREHENSION_RE = re.compile(
    r'^(?:这个|那个|这些|那些|它们|它|我|你|他|她|我们|你们|他们)\s*(?:不|没|有|是|能|会|行|好|对|错)'
)


def _is_question(text: str) -> bool:
    """True if text is a question or comprehension probe, not an intent."""
    return bool(_Q_RE.match(text) or _Q_CJK_RE.match(text) or _COMPREHENSION_RE.match(text))


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------

def _clean_intent(text: str) -> Optional[str]:
    """Validate and clean an extracted intent string."""
    if not text:
        return None
    text = text.strip()
    text = re.sub(r'[.。!！?？\s]+$', '', text)
    if len(text) < 3:
        return None
    if len(text) > 150:
        text = text[:147] + "..."
    return text


def extract_intent(user_message: str) -> Optional[str]:
    """Extract a one-line intent from the user message.

    Returns the cleaned intent or None if no meaningful intent exists.

    Does NOT strip action verbs (run/fix/test/编辑 etc.) — those ARE the intent.
    Only strips polite fillers, greetings, and question words.
    """
    if not user_message or len(user_message.strip()) < 3:
        return None

    text = user_message.strip()

    # 1. Strip greetings
    core = _GREETINGS.sub('', text).strip()
    if not core or len(core) < 3:
        return None

    # 2. Strip polite/request fillers (preserves action verbs)
    core = _FILLERS.sub('', core).strip()
    if not core or len(core) < 3:
        return None

    # 3. Iteratively strip remaining CJK noise
    for prefix in _CJK_NOISE:
        stripped = re.sub(r'^' + re.escape(prefix) + r'\s*', '', core, count=1)
        if stripped != core:
            core = stripped.strip()

    if not core or len(core) < 3:
        return None

    # 4. Take only first line (ignore multi-line context)
    core = core.split('\n')[0].strip()

    # 5. Reject pure questions
    if _is_question(core):
        return None

    # 6. Reject bare commands
    if _is_bare_command(core):
        return None

    # 7. Reject if core is still too short after all processing
    if len(core) < 4:
        return None

    return _clean_intent(core)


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

_SCOPE_CREEP_INDICATORS = frozenset({
    "refactor", "optimize", "improve", "clean up", "modernize", "upgrade",
    "重构", "优化", "改善", "清理", "现代化", "升级",
    "add feature", "new feature", "implement", "build", "create",
    "添加功能", "新功能", "实现", "构建", "创建",
    "write doc", "add test", "update readme", "generate docs",
    "写文档", "加测试", "更新说明", "生成文档",
})


def _extract_action_keywords(intent: str) -> set[str]:
    """Extract core action keywords from an intent string."""
    words = set()
    pattern = r'([a-zA-Z0-9]+|[\u4e00-\u9fff]+)'
    for match in re.finditer(pattern, intent.lower()):
        word = match.group(0)
        if len(word) >= 2:
            words.add(word)
    return words


def enforce_intent(intent: str, tool_calls: list[dict]) -> Optional[str]:
    """Check if tool calls match the extracted intent.

    Returns a correction message if deviation is detected, or None if aligned.

    HARD constraint: when it returns a non-empty string, the caller MUST inject
    it into the system prompt before the next API call.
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

        # Support both OpenAI (function.name) and abstract (tool) formats
        tool_name = ""
        args_str = ""
        if "function" in tc:
            func = tc["function"]
            if isinstance(func, dict):
                tool_name = func.get("name", "")
                args_str = func.get("arguments", "")
        if not tool_name and "tool" in tc:
            tool_name = str(tc.get("tool", ""))
            args_str = tc.get("args", "")

        # Map abstract tool names to concrete write tools
        _WRITE_ABSTRACT = {"edit", "write", "create", "delete", "move",
                           "rename", "add", "remove", "update", "modify",
                           "edit_write", "file_edit", "file_write", "patch_file"}
        if tool_name in _WRITE_ABSTRACT:
            tool_name = "write_file"

        args_lower = args_str.lower() if isinstance(args_str, str) else str(args_str).lower()
        for indicator in _SCOPE_CREEP_INDICATORS:
            if indicator in args_lower:
                corrections.append(f"Tool '{tool_name}' contains scope-creep indicator '{indicator}'. Stick to: {intent}")
                break

        path = ""
        if isinstance(args_str, str):
            m = re.search(r'"(?:path|file_path)"\s*:\s*["\']([^"\']+)["\']', args_str)
            if not m:
                m = re.search(r'(?:path|file_path)\s*[:=]\s*["\']?([^"\'\s]+)["\']?', args_str)
            if m:
                path = m.group(1).lower()
        elif isinstance(args_str, dict):
            path = args_str.get("path", args_str.get("file_path", "")).lower()

        if not path:
            continue

        if tool_name in {"write_file", "patch", "terminal", "execute_code"}:
            has_relevant_path = any(kw in path for kw in intent_keywords if len(kw) >= 3)
            if not has_relevant_path and len(path) > 5:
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


# ── Risk Tier Classification ──────────────────────────────────────

# Word-boundary patterns (supports both ASCII and CJK)
_WB_BEFORE = r"(?:^|(?<=[^A-Za-z0-9_]))"
_WB_AFTER = r"(?:$|(?=[^A-Za-z0-9_]))"


def _wb(alternation: str) -> "re.Pattern":
    return re.compile(_WB_BEFORE + "(?:" + alternation + ")" + _WB_AFTER)


_INTENT_PATTERNS: list[tuple[str, re.Pattern, list[str]]] = [
    ("delete", _wb(r"deletes?|delete|删除|remove|rmdirs?"), ["destructive"]),
    ("refactor", _wb(r"refactors?|refactor|重构|restructure|cleanup|清理"), ["refactor"]),
    ("migrate", _wb(r"migrates?|migrate|迁移|port"), ["migration"]),
    ("fix", _wb(r"fixes?|fix|修复|修补|修正|patch|resolve"), ["bugfix"]),
    ("write", _wb(r"writes?|write|写|创作|生成|produce|generate|create|新建"), ["creation"]),
    ("build", _wb(r"builds?|build|构建|编译|make|compile"), ["build"]),
    ("install", _wb(r"installs?|install|安装|setups?"), ["installation"]),
    ("deploy", _wb(r"deploys?|deploy|部署|上线|ship|release"), ["deployment"]),
    ("config", _wb(r"configs?|config|配置|settings?"), ["configuration"]),
    ("debug", _wb(r"debug|调试|排查|定位|troubleshoot"), ["debugging"]),
    ("optimize", _wb(r"optimizes?|optimize|优化|性能优化|加速|perfs?|perf"), ["optimization"]),
    ("compress", _wb(r"compresses?|compress|压缩|compact|收敛|摘要"), ["compression"]),
    ("test", _wb(r"tests?|test|测试|跑测试|verifies?|verify|验证"), ["testing"]),
    ("loop", _wb(r"loops?|loop|循环|定时|cron|autoresearch"), ["loop"]),
    ("document", _wb(r"documents?|document|文档|docs?"), ["documentation"]),
    ("research", _wb(r"researches?|research|研究|调研|分析"), ["research"]),
    ("review", _wb(r"reviews?|review|审查|审计|reviewer"), ["review"]),
    ("plan", _wb(r"plans?|plan|计划|规划|design|架构"), ["planning"]),
]

TIER2_SIGNALS = [
    _wb(r"strict|严格|hard.?gate|planned.run|计划执行|强制执行"),
    _wb(r"core.workflow|核心工作流|self.evolve|自我进化|loop.system|循环系统"),
    _wb(r"regression.?critical|回归敏感|验证关键"),
    _wb(r"governance|治理|宪章|constitutions?|宪法"),
]

TIER0_SIGNALS = [
    _wb(r"one.line|一行|single.file|单文件|trivial|琐碎|微小"),
    _wb(r"naming|命名|文案|措辞"),
    _wb(r"typos?|typo|拼写|语法错误"),
    _wb(r"quick.fix|快速修复|小改动"),
    _wb(r"direct|直接|简单"),
]

TIER_DESCRIPTIONS = {
    "0": "低风险 — 可直接执行，无需复杂编排",
    "1": "标准风险 — 建议标准闭环：执行 → 验证 → 确认",
    "2": "高风险 — 需严格审查 + hard-gate 验证",
}


def classify_intent(text: str) -> dict:
    """Classify user intent with risk tier, confidence, and tags.

    Returns:
        {
            "primary_intent": str,   # e.g. "fix", "write", "debug"
            "tags": list[str],       # e.g. ["bugfix"]
            "tier": str,             # "0" | "1" | "2"
            "confidence": float,     # 0.0 - 0.95
            "tier_description": str, # human-readable tier label
        }
    """
    if not text or len(text.strip()) < 2:
        return {
            "primary_intent": "general",
            "tags": [],
            "tier": "1",
            "confidence": 0.1,
            "tier_description": TIER_DESCRIPTIONS["1"],
        }

    text_lower = text.lower()

    # Match intent patterns
    matched = [(name, tags) for name, pat, tags in _INTENT_PATTERNS if pat.search(text_lower)]
    primary = matched[0][0] if matched else "general"
    all_tags = list(set(t for _, tg in matched for t in tg))

    # Determine tier (tier2 overrides tier0)
    tier2_count = sum(1 for p in TIER2_SIGNALS if p.search(text_lower))
    tier0_count = sum(1 for p in TIER0_SIGNALS if p.search(text_lower))

    if tier2_count > 0:
        tier = "2"
    elif tier0_count > 0:
        tier = "0"
    else:
        tier = "1"

    signal_count = len(matched) + tier2_count + tier0_count
    confidence = min(0.95, 0.3 + 0.1 * signal_count)

    return {
        "primary_intent": primary,
        "tags": all_tags,
        "tier": tier,
        "confidence": round(confidence, 2),
        "tier_description": TIER_DESCRIPTIONS[tier],
    }
