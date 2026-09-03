"""Intent Layer — extract and inject user intent to reduce scope creep.



Aligns with Fable 5 R2 (provide intent/motivation) and CLAUDE.md

"state goal and boundaries up front."



Uses lightweight regex + keyword matching — no external API calls.

If intent cannot be extracted, silently degrades (returns None).

"""



from __future__ import annotations



import re

import json

from typing import Optional



from .evidence_tracker import MUTATING_TOOLS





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

    # Chinese filler: 一下

    r'一下\s*'

    r'|'

    # Chinese question words (these are NOT intents — reject after stripping)

    r'(?:怎么|如何|为什么|什么|哪里|什么时候|谁|是不是|有没有|能不能|好不好|怎样)\s*'

    r'|'

    # English: check/view/look at/look for/look into/review/test/run/execute/process/analyze/investigate

    r'(?:check|view|look\s+(?:at|for|into)|review|test|run|execute|process|investigate)\s*'

    r')',

    re.IGNORECASE,

)



# Action verbs that anchor the start of the intent

# NOTE: Single-character verbs like "开", "关", "建" are intentionally excluded

# because they cause false matches in CJK text (e.g., "开始" contains "开").

# Users can still extract intents with these via multi-char variants.

_ACTION_VERBS = [

    # Chinese action verbs (sorted longest-first for greedy match)

    "修复", "修好", "改正", "修改", "改动", "变更", "调整", "重构", "重做",

    "添加", "删除", "移除", "清除", "去掉",

    "写作", "创建", "新建", "构建",

    "实现", "搜索", "查找", "列出",

    "生成", "设计", "规划", "安排",

    "优化", "改善",

    "调试", "部署", "监控",

    "启动", "停止", "关闭",

    "分析", "审查",

    # English action verbs

    "fix", "change", "modify", "update", "add", "remove", "delete",

    "create", "build", "implement", "refactor", "analyze", "review",

    "check", "verify", "test", "deploy", "optimize", "search", "find",

    "list", "generate", "design", "plan", "schedule", "monitor",

    "start", "stop", "restart", "install", "setup", "configure",

    "run", "execute", "make", "do", "try",

]



# Additional prefix patterns to strip iteratively (e.g., "怎么运行" → strip "怎么" then "running")

_ADDITIONAL_PREFIXES = [

    '怎么', '如何', '为什么', '什么', '哪里', '什么时候', '谁',

    '是不是', '有没有', '能不能', '好不好', '怎样',

    '运行', '执行', '处理', '查看', '检查', '看看', '看一下',

    '研究', '调研', '了解', '测试', '一下',

]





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



    # Step 3b: Iteratively strip additional prefixes that may remain

    # Handles nested patterns like "怎么运行..." → "运行..."

    core = core.strip()

    changed = True

    while changed:

        changed = False

        for prefix in _ADDITIONAL_PREFIXES:

            stripped = re.sub(r'^' + re.escape(prefix) + r'\s*', '', core, count=1)

            if stripped != core:

                core = stripped.strip()

                changed = True

                break  # Restart the loop after a change



    if not core or len(core.strip()) < 3:

        return None



    # If stripping a prefix left text that STARTS with an action verb,

    # check whether it's a bare command (e.g., "npm install") vs a real intent

    # (e.g., "fix the login page"). A bare command has no meaningful object.

    first_word = core.split()[0].lower() if core.split() else ''

    if first_word in ('fix', 'change', 'modify', 'update', 'add', 'remove', 'delete',

                       'create', 'build', 'implement', 'refactor', 'analyze', 'review',

                       'check', 'verify', 'test', 'deploy', 'optimize', 'search', 'find',

                       'list', 'generate', 'design', 'plan', 'schedule', 'monitor',

                       'start', 'stop', 'restart', 'install', 'setup', 'configure',

                       'run', 'execute', 'make', 'do', 'try'):

        # Reject if the whole text is ≤ 2 words (bare command) but keep longer ones

        # Relaxed from (word_count <= 2 and len(core) <= 20) to (word_count <= 2 and len(core) <= 15)

        # Allows legitimate short intents like "fix login bug" (2 words, 13 chars)

        word_count = len(core.split())

        if word_count <= 2 and len(core) <= 15:

            return None

    # Also reject CJK verbs at the very start if the text is very short

    cjk_verbs_start = ('修复', '修好', '改正', '修改', '改动', '变更', '调整', '重构', '重做',

                       '添加', '删除', '去掉', '移除', '清除',

                       '写作', '创建', '新建', '构建',

                       '实现', '搜索', '查找', '列出',

                       '生成', '设计', '规划', '安排',

                       '优化', '改善',

                       '调试', '部署', '监控',

                       '启动', '停止', '关闭',

                       '分析', '审查')

    for v in cjk_verbs_start:

        if core.startswith(v):

            rest = core[len(v):]

            if not rest.strip():  # relax: reject only pure-verb commands (empty object), accept short legit intents

                return None

            break



    # ponytail: N1 fix — strip quoted strings before verb search so `\bfix\b`
# doesn't match `'fix'` inside `-m 'fix'`. Single-line guard at shared function.
    core_clean = re.sub(r"'[^']*'|\"[^\"]*\"", "", core)
    # Step 4: Find the first action verb in the core text (cleaned of quotes)

    # Use regex-based matching with proper CJK/Latin word boundaries.

    # Prefer longer matches at the same position (greedy longest-first).
    # ponytail: N1 fix -- strip quoted strings before verb search
    # so the word `fix` inside `-m 'fix'` is not matched as intent
    core = re.sub(r"'[^']*'|\"[^\"]*\"", "", core).strip()
    if not core or len(core) < 3:
        return None

    best_start = len(core)
    best_match_len = 0



    for verb in _ACTION_VERBS:

        # Build a pattern that matches the verb with proper word boundaries:

        # - For Latin verbs: require non-word char or start/end of string after match

        # - For CJK verbs: require non-CJK char or start/end of string after match

        if any('\u4e00' <= c <= '\u9fff' for c in verb):

            # CJK verb: boundary is non-CJK char, whitespace, punctuation, or string end

            pattern = re.escape(verb) + r'(?=[\s,，。！？.!?;；:：\-—/\\(\)（）\u4e00-\u9fff]|$)'

        else:

            # Latin verb: use \b word boundary

            pattern = r'\b' + re.escape(verb) + r'\b'



        m = re.search(pattern, core, re.IGNORECASE)

        if m and m.start() < best_start:

            best_start = m.start()

            best_match_len = len(verb)

        elif m and m.start() == best_start and len(verb) > best_match_len:

            # Same starting position: prefer the longer verb

            best_match_len = len(verb)



    if best_start < len(core):

        intent = core[best_start:].strip()

    else:

        # No clear action verb found — use the whole core

        # But reject pure questions

        if re.match(r'^(how|what|when|where|why|who|is|are|do|does|can|could|would)', core, re.IGNORECASE):

            return None

        # Also reject Chinese question patterns

        if re.match(r'^(怎么|如何|为什么|什么|哪里|什么时候|谁|是不是|有没有|能不能|好不好|怎样)', core, re.IGNORECASE):

            return None

        intent = core.strip()

        # After using the whole core, check if it starts with a Chinese question word

        # that wasn't stripped (e.g., "为什么这个不行" → core = "为什么这个不行")

        if re.match(r'^(怎么|如何|为什么|什么|哪里|什么时候|谁|是不是|有没有|能不能|好不好|怎样)', intent):

            return None

        # Also reject if the core looks like a complaint/question rather than an intent

        # e.g., "这个不行" (this doesn't work), "那个有问题" (that has a problem)

        if re.match(r'^(这个|那个|这些|那些|它们|它|我|你|他|她|我们|你们|他们)\s*(?:不|没|有|是|能|会|行|好|对|错|错|对|行|好)', intent):

            return None



    # If the action verb was found near the start of the remaining text,

    # the whole core is likely a bare command (e.g., "npm install") rather than an intent.

    # Reject short intents (< 5 chars) when verb is at position <= 3.

    if best_start <= 3 and len(intent) < 5 and intent.isascii():

        return None

    # Reject if the intent is a known bare command pattern: [tool] [verb]

    # e.g., "npm install", "run tests", "start the server"

    words = intent.split()

    if len(words) <= 3 and len(words) >= 2:

        last_word = words[-1].lower()

        if last_word in ('fix', 'change', 'modify', 'update', 'add', 'remove', 'delete',

                          'create', 'build', 'implement', 'refactor', 'analyze', 'review',

                          'check', 'verify', 'test', 'deploy', 'optimize', 'search', 'find',

                          'list', 'generate', 'design', 'plan', 'schedule', 'monitor',

                          'start', 'stop', 'restart', 'install', 'setup', 'configure',

                          'run', 'execute', 'make', 'do', 'try'):

            return None

    # Also reject single-word intents that are action verbs

    if len(words) == 1:

        w = words[0].lower()

        if w in ('fix', 'change', 'modify', 'update', 'add', 'remove', 'delete',

                  'create', 'build', 'implement', 'refactor', 'analyze', 'review',

                  'check', 'verify', 'test', 'deploy', 'optimize', 'search', 'find',

                  'list', 'generate', 'design', 'plan', 'schedule', 'monitor',

                  'start', 'stop', 'restart', 'install', 'setup', 'configure',

                  'run', 'execute', 'make', 'do', 'try'):

            return None

        # Reject single generic words that aren't meaningful intents

        if w in ('tests', 'test', 'files', 'file', 'code', 'bug', 'bugs', 'fix', 'fixes'):

            return None

    # Reject if the intent is a known bare command pattern: [tool] [verb]

    # e.g., "npm install", "pip install", "git commit"

    if re.match(r'^[\w\./\-]+\s+(?:install|run|test|build|deploy|start|stop|restart|compile|clean|format|commit|push|pull|serve|dev|init|setup|lint|list)$', intent, re.IGNORECASE):

        return None

    # ponytail: also catch [verb] [args] patterns where tool name was stripped

    # e.g. "运行 pip install requests" → intent becomes "install requests"

    if words and words[0].lower() in ('install', 'run', 'test', 'build', 'deploy',

                                        'start', 'stop', 'restart', 'compile', 'clean',

                                        'format', 'commit', 'push', 'pull', 'serve',

                                        'dev', 'init', 'setup', 'lint'):

        if len(words) <= 3 and len(intent) <= 25:

            return None

    # ponytail: catch "[tool] [args]" where tool is a known CLI binary

    _cli_tools = {'python', 'python3', 'py', 'pip', 'pip3', 'npm', 'npx', 'pnpm',

                  'yarn', 'cargo', 'go', 'rustc', 'node', 'deno', 'bun', 'java',

                  'javac', 'make', 'cmake', 'gcc', 'g++', 'clang', 'swift', 'dotnet',

                  'gradle', 'mvn', 'ant', 'webpack', 'vite', 'esbuild', 'tsup',

                  'docker', 'kubectl', 'helm', 'terraform', 'ansible', 'git', 'svn',

                  'hg', 'bzr', 'crystal', 'elixir', 'mix', 'hex', 'npm', 'npm',

                  'webpack', 'babel', 'eslint', 'prettier', 'mocha', 'jest', 'pytest',

                  'unittest', 'go', 'rustc', 'cargo', 'swift', 'swiftlint', 'rake',

                  'bundle', 'gem', 'composer', 'phar', 'sbt', 'scala'}

    if words and words[0].lower() in _cli_tools:

        if len(words) <= 4 and len(intent) <= 30:

            return None

    # Reject "[verb] [noun]" patterns where noun is generic

    # e.g., "start the server" → reject because "start" is an action verb at position 0

    # and the rest is generic filler

    if best_start <= 1 and len(words) >= 2:

        first_word_lower = words[0].lower()

        if first_word_lower in ('start', 'stop', 'run', 'test', 'build', 'deploy',

                                 'install', 'setup', 'configure', 'clean', 'format'):

            return None

    # Reject Chinese bare command patterns: [verb] [object] where verb is a common action

    # e.g., "安装依赖", "运行npm install" → these are commands, not intents

    # Threshold relaxed from 6 → 4 to allow short legitimate intents like "安装依赖"

    cjk_action_verbs = ('安装', '运行', '执行', '处理', '查看', '检查', '看看', '研究',

                        '调研', '了解', '测试', '调试', '部署', '监控',

                        '启动', '停止', '关闭', '分析', '审查')

    for v in cjk_action_verbs:

        if intent.startswith(v):

            rest = intent[len(v):]

            rest_stripped = rest.strip()

            if not rest_stripped or rest_stripped.startswith('一下'):

                return None

            break



    cleaned = _clean_intent(intent)

    if cleaned is None:

        return None



    return cleaned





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



# Keywords that indicate scope creep — operations that go beyond the stated intent

# NOTE: "implement", "build", "create", "实现", "构建", "创建" are intentionally NOT included

# because they are common core action verbs in user requests (e.g. "create a file").

# Scope creep detection relies on path-relevance checks in enforce_intent(), not keyword blocking.

_SCOPE_CREEP_INDICATORS = frozenset({

    # Refactoring / optimization (not in original request)

    "refactor", "optimize", "improve", "clean up", "modernize", "upgrade",

    "重构", "优化", "改善", "清理", "现代化", "升级",

    # Feature additions (not in original request)

    "add feature", "new feature", "添加功能", "新功能",

    # Documentation / tests (unless explicitly requested)

    "write doc", "add test", "update readme", "generate docs",

    "写文档", "加测试", "更新说明", "生成文档",

})





def _extract_action_keywords(intent: str) -> set[str]:

    """Extract the core action keywords from an intent string.



    # ponytail: CJK and ASCII are separate word boundaries. The old regex

    # r'[\w一-鿿]+' merged "修复hermes登录页面的bug" into a single 15-char token.

    # We split on ASCII-vs-CJK boundaries so each gets its own token.

    """

    words = set()

    # Split: CJK chars, ASCII/Latin words, and numbers become separate tokens

    # ponytail: \w matches Unicode letters, merging 'hermes登录页面' into one token.

    # Use [A-Za-z0-9_] for ASCII-only to properly separate CJK from Latin

    tokens = re.findall(r'([一-鿿]+|[A-Za-z0-9_]+)', intent.lower())

    for word in tokens:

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

            m = re.search(r'(?:["\']path["\']\s*:|path\s*[:=])\s*["\']([^"\']+)["\']', args_str)

            if m:

                path = m.group(1).lower()

            else:

                # Fallback: try to parse as JSON dict (handles {"path": "..."} directly)

                try:

                    parsed = json.loads(args_str)

                    if isinstance(parsed, dict):

                        path = str(parsed.get("path") or parsed.get("file_path") or "").lower()

                except (json.JSONDecodeError, TypeError):

                    pass

        elif isinstance(args_str, dict):

            path = args_str.get("path", args_str.get("file_path", "")).lower()



        if not path:

            continue



        # Check if the target path is completely unrelated to intent

        # (heuristic: if the path contains none of the intent keywords and the

        # tool is a write/execute operation, flag it as potential scope creep)

        if tool_name in MUTATING_TOOLS:

            path_normalized = path.replace("\\", "/")

            path_parts = [p for p in path_normalized.split("/") if p]

            has_relevant_path = any(kw in path_parts for kw in intent_keywords if len(kw) >= 3)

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

