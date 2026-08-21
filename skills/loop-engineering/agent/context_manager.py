"""Context Manager — 内嵌于 loop_runner，每轮自动检测并压缩。

不需要人工触发，不需要外部 CLI。每轮循环自动执行：
  1. 累加当前轮产出(build 结果、verify 输出、review)
  2. 检测是否超过上下文阈值
  3. 超标则自动压缩到 40%，注入下一轮系统上下文
"""
import os, json, tempfile, re, time

STATE_PATH = os.path.join(tempfile.gettempdir(), "loop-engineering", "ctx_state.json")
os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)

DEFAULT_LIMIT = 40000    # chars ≈ 10000 tokens
RATIO = 0.4              # 压缩到 40%


class ContextManager:
    """自动上下文管理器，每轮循环调用 check() 即可"""

    def __init__(self, char_limit=DEFAULT_LIMIT):
        self.limit = char_limit
        self.chunks = []       # 当前未压缩的产出
        self.summary = ""      # 已压缩的历史摘要
        self.total = 0
        self.compress_count = 0
        self._load()

    def _load(self):
        try:
            if os.path.exists(STATE_PATH):
                with open(STATE_PATH) as f:
                    s = json.load(f)
                    self.chunks = s.get("chunks", [])
                    self.summary = s.get("summary", "")
                    self.total = s.get("total", 0)
                    self.compress_count = s.get("compress_count", 0)
        except Exception:
            pass

    def _save(self):
        try:
            with open(STATE_PATH, "w") as f:
                json.dump({
                    "chunks": self.chunks,
                    "summary": self.summary,
                    "total": self.total,
                    "compress_count": self.compress_count,
                    "updated": time.time()
                }, f, ensure_ascii=False)
        except Exception:
            pass

    def record(self, text):
        """记录本轮产出(build/verify/review 结果等)"""
        if not text or not text.strip():
            return
        self.chunks.append(text.strip())
        self.total += len(text)
        self._save()

    def check(self):
        """
        每轮循环调用。
        返回 {"action": "ok"} 或 {"action": "compressed", "chars_before": N, "chars_after": N}
        """
        if self.total <= self.limit:
            return {"action": "ok", "chars": self.total}

        # 合并摘要 + 所有 chunk 后压缩
        full = self.summary + "\n" + "\n".join(self.chunks)
        compressed = self._compress(full)
        old = self.total
        self.summary = compressed
        self.chunks = []
        self.total = len(compressed)
        self.compress_count += 1
        self._save()

        return {
            "action": "compressed",
            "chars_before": old,
            "chars_after": len(compressed),
            "count": self.compress_count
        }

    def get_injection(self):
        """获取要注入下一轮上下文的摘要文本"""
        if not self.summary:
            return ""
        return "[上下文摘要]\n" + self.summary[:8000]

    def _compress(self, text):
        """Smart compression: preserves key findings, strips routine content.

        Sections with failure/error/critic markers get full retention.
        Routine sections (all passed, status checks) get compressed to key lines.
        """
        lines = text.split("\n")
        meaningful = [l for l in lines if l.strip() and len(l.strip()) > 3]
        # If content is small enough, keep as-is (but ensure < limit to avoid infinite loop)
        if len(meaningful) <= 15:
            result = text
            if len(result) > self.limit:
                result = result[:int(self.limit * 0.5)]
            return result

        # Section-aware parsing: group by headers (# markers)
        sections = []  # list of (is_critical, [lines])
        current_lines = []
        current_critical = False
        for line in meaningful:
            if line.strip().startswith("#"):
                if current_lines:
                    sections.append((current_critical, list(current_lines)))
                current_lines = [line]
                # Critical sections: contain failure/error/review/critic indicators
                current_critical = any(
                    kw in line.lower()
                    for kw in ["fail", "error", "critic", "review", "issue", "bug",
                               "fix", "warning", "missing", "broken", "crash",
                               "失败", "错误", "发现", "审查", "修复", "警告", "缺失"]
                )
            else:
                current_lines.append(line)
                # Upgrade to critical if content has findings
                line_lower = line.lower()
                if any(
                    kw in line_lower
                    for kw in ["fail", "error", "critic", "issue", "bug",
                               "fix", "warning", "missing", "broken", "crash",
                               "失败", "错误", "发现", "审查", "修复", "警告", "缺失"]
                ):
                    current_critical = True
        if current_lines:
            sections.append((current_critical, list(current_lines)))

        # Priority sort: critical first, then by length descending
        critical = [(i, c) for i, (crit, c) in enumerate(sections) if crit]
        routine = [(i, c) for i, (crit, c) in enumerate(sections) if not crit]

        # Keep critical sections in full, routine compressed to first+last
        keep_lines = []
        # Critical first (full content)
        for _, content in critical:
            keep_lines.extend(content)
        # Routine (first + last line only)
        for _, content in routine:
            if content:
                keep_lines.append(content[0])
                if len(content) > 1:
                    keep_lines.append(content[-1])

        # If we still exceed limit, apply ratio truncation
        if len(keep_lines) > 20:
            keep = max(8, int(len(keep_lines) * RATIO))
            # Keep critical portion intact, trim routine
            critical_count = sum(len(c) for _, c in critical)
            if critical_count <= keep:
                keep_lines = keep_lines[:keep]
            else:
                # Even critical overflows — keep head + tail of critical
                head = keep // 3
                tail = keep // 3
                keep_lines = keep_lines[:head] + keep_lines[-tail:]

        stats = f"[已压缩: 原始{len(meaningful)}行 → {len(keep_lines)}行]"
        result = stats + "\n" + "\n".join(keep_lines[:30])
        # Hard limit: ensure output is at most 50% of threshold to prevent re-compression
        if len(result) > int(self.limit * 0.5):
            result = result[:int(self.limit * 0.4)]
        return result

    def reset(self):
        self.chunks = []
        self.summary = ""
        self.total = 0
        self.compress_count = 0
        self._save()


# 全局单例
ctx_mgr = ContextManager()
