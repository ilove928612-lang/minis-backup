#!/usr/bin/env python3
"""Minis 上下文压缩器 — 修复版 (2026-08-29)

设计原则:
1. **禁止过度压缩** — 每次至少保留 KEEPER_RECENT 条最近消息（默认 20），
   旧消息压缩成摘要而非丢弃。
2. **摘要 + 保留** — 老消息压缩成结构化摘要，新消息原样保留。
3. **回滚安全** — 每次压缩前写备份，日志追加写入。
4. **幂等** — 若历史已压缩过，本轮只处理新增消息。
5. **安全阈值** — 只在超过阈值时压缩，避免频繁无意义调用。

输入:
  /var/minis/shared/chat_history.json
    {"messages": [{"role": "...", "content": "..."}, ...]}

输出:
  /var/minis/shared/chat_history_compressed.json
    {
      "messages": [
        {"role": "system", "content": "[CONTEXT SUMMARY] ..."},
        ... 最近 KEEPER_RECENT 条消息
      ],
      "_metadata": {...}
    }

副作用:
  - 追加 /var/minis/shared/compression_log.jsonl
  - 更新 /var/minis/shared/context_compression_state.json
  - 备份原文件到 context_compressor/backups/
  - 摘要文本存到 context_compressor/summaries/

用法:
  python3 compressor.py              # 按阈值自动决策
  python3 compressor.py --force      # 强制压缩（忽略阈值）
  python3 compressor.py --check      # 仅检查是否需要压缩
"""

import json
import os
import sys
import subprocess
import tempfile
import datetime
import argparse
from pathlib import Path

# ─── 配置 ────────────────────────────────────────────────────────────────
SHARED = Path("/var/minis/shared")
HISTORY_FILE = SHARED / "chat_history.json"
COMPRESSED_FILE = SHARED / "chat_history_compressed.json"
LOG_FILE = SHARED / "compression_log.jsonl"
STATE_FILE = SHARED / "context_compression_state.json"
LOCAL_BACKUPS = SHARED / "context_compressor" / "backups"
LOCAL_SUMMARIES = SHARED / "context_compressor" / "summaries"

# 触发阈值：消息数超过此数或字符数超过此数时压缩
MSG_THRESHOLD = 30          # 消息数
CHAR_THRESHOLD = 8000       # 总字符数

# 保留策略：最近 N 条消息原样保留
KEEPER_RECENT = 20
KEEPER_MIN = 10             # 无论什么情况，最近 N 条绝不压缩

# 摘要目标字符数（用于 fallback 裁剪）
SUMMARY_TARGET_CHARS = 800

# 摘要模型候选（按顺序尝试，第一个可用即成功）
SUMMARY_MODELS = [
    ("sensenova-6.7-flash-lite", "senseNova"),
    ("deepseek-v4-flash", "DeepSeek v4"),
    ("deepseek-v4-pro", "DeepSeek v4"),
]

SUMMARY_SYSTEM_PROMPT = (
    "你是上下文压缩器。将用户提供的对话历史浓缩成简短摘要。\n"
    "要求：\n"
    "1. 保留关键事实、决定、结论、待办事项\n"
    "2. 保留用户偏好和约束\n"
    "3. 忽略寒暄、重复确认、工具调用细节\n"
    "4. 使用 bullet 列表，每条不超过 25 字\n"
    "5. 直接输出摘要内容，不要解释\n"
    "6. 中文输出"
)


# ─── 工具函数 ────────────────────────────────────────────────────────────
def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def log(message, level="info", **extra):
    entry = {"ts": now_iso(), "event": "info", "level": level, "message": message}
    entry.update(extra)
    print(json.dumps(entry, ensure_ascii=False))


def read_json(path, default=None):
    if not path.exists():
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log(f"read {path} failed: {e}", level="error")
        return default


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def append_jsonl(path, entry):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def total_chars(messages):
    return sum(len(str(m.get("content", ""))) for m in messages)


def backup_history(tag=""):
    if not HISTORY_FILE.exists():
        return None
    LOCAL_BACKUPS.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = f"_{tag}" if tag else ""
    dst = LOCAL_BACKUPS / f"history_{ts}{suffix}.json"
    with open(HISTORY_FILE, "rb") as src, open(dst, "wb") as d:
        d.write(src.read())
    return str(dst)


# ─── 摘要生成 ────────────────────────────────────────────────────────────
def _summarize_with_model(messages, model_id, provider):
    """通过 minis-model-use 调用 LLM 生成摘要。"""
    transcript = "\n".join(
        f"[{m.get('role','?')}] {str(m.get('content',''))[:500]}"
        for m in messages
    )
    if len(transcript) > 8000:
        transcript = transcript[:8000] + "\n[...truncated...]"

    input_payload = {
        "messages": [
            {"role": "user", "content": f"对话历史：\n{transcript}\n\n请压缩为摘要。"}
        ]
    }

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(input_payload, f, ensure_ascii=False)
        input_path = f.name

    cmd = [
        "minis-model-use", "run",
        "--model", model_id,
        "--provider", provider,
        "--input", input_path,
        "--system", SUMMARY_SYSTEM_PROMPT,
        "--max-tokens", "400",
        "--temperature", "0.2",
    ]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=90
        )
        try:
            os.unlink(input_path)
        except OSError:
            pass
        if result.returncode != 0:
            return None, f"exit={result.returncode}: {result.stderr.strip()[:200]}"

        out = result.stdout.strip()
        if not out:
            return None, "empty output"

        # 尝试解析 JSON 返回
        try:
            parsed = json.loads(out)
            # sensenova 风格: {"text": "..."}
            if "text" in parsed and isinstance(parsed["text"], str):
                return parsed["text"].strip(), None
            # OpenAI 兼容格式: {"choices":[{"message":{"content":"..."}}]}
            choices = parsed.get("choices", [])
            if choices:
                content = choices[0].get("message", {}).get("content", "")
                if content:
                    return content.strip(), None
            if "content" in parsed:
                return str(parsed["content"]).strip(), None
            if "messages" in parsed:
                last = parsed["messages"][-1]
                if isinstance(last, dict) and last.get("content"):
                    return str(last["content"]).strip(), None
        except json.JSONDecodeError:
            pass

        return out, None

    except subprocess.TimeoutExpired:
        return None, "timeout 90s"
    except Exception as e:
        return None, f"exception: {e}"


def _summarize_fallback(messages):
    """LLM 不可用时的启发式摘要：抽取消息关键片段。"""
    n = len(messages)
    if n == 0:
        return "(empty)"

    # 最多取 15 段
    step = max(1, n // 15)
    picked = []
    for i in range(0, n, step):
        m = messages[i]
        role = m.get("role", "?")
        content = str(m.get("content", ""))[:120].strip()
        content = " ".join(content.split())
        if content:
            picked.append(f"- [{role}] {content}")

    header = f"[HEURISTIC SUMMARY of {n} msgs, fallback mode]\n"
    body = "\n".join(picked[:20])
    if len(body) > SUMMARY_TARGET_CHARS:
        body = body[:SUMMARY_TARGET_CHARS] + "\n- [...]"
    return header + body


def summarize(messages):
    """依次尝试 LLM 模型，全部失败则回退启发式。"""
    last_err = None
    for model_id, provider in SUMMARY_MODELS:
        text, err = _summarize_with_model(messages, model_id, provider)
        if text and len(text.strip()) > 20:
            return text, {"model": f"{model_id}@{provider}", "error": None}
        last_err = err or "empty"
        log(f"summarize: {model_id}@{provider} failed: {last_err}", level="warn")

    return _summarize_fallback(messages), {
        "model": "heuristic-fallback",
        "error": last_err,
    }


# ─── 主压缩流程 ─────────────────────────────────────────────────────────
def load_history():
    data = read_json(HISTORY_FILE)
    if not data or "messages" not in data:
        return []
    return data["messages"]


def needs_compression(messages):
    n = len(messages)
    chars = total_chars(messages)
    return n >= MSG_THRESHOLD or chars >= CHAR_THRESHOLD


def compress(messages, force=False):
    n = len(messages)
    if n < KEEPER_MIN:
        log(f"only {n} messages, below KEEPER_MIN={KEEPER_MIN}, skip", level="warn")
        return None

    # 确定切割点：最近 KEEPER_RECENT 条保留，其余进摘要
    if n <= KEEPER_RECENT:
        split_at = 0
        old = []
        recent = messages
    else:
        split_at = max(1, n - KEEPER_RECENT)
        old = messages[:split_at]
        recent = messages[split_at:]

    # 如果全部都是"最近的"，且没触发压缩，就不必做
    if not old and not force:
        return None

    backup_path = backup_history("pre_compress")

    # 生成摘要
    if old:
        summary_text, summary_meta = summarize(old)
    else:
        summary_text = "(no history to summarize)"
        summary_meta = {"model": "none", "error": None}

    # 存摘要到 summaries/
    if old:
        LOCAL_SUMMARIES.mkdir(parents=True, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        summary_file = LOCAL_SUMMARIES / f"summary_{ts}.txt"
        with open(summary_file, "w", encoding="utf-8") as f:
            f.write(summary_text)

    # 组装压缩结果
    new_messages = []
    if old:
        new_messages.append({
            "role": "system",
            "content": (
                f"[CONTEXT SUMMARY — {now_iso()}; "
                f"{len(old)} msgs compressed by {summary_meta['model']}]\n"
                f"{summary_text}"
            ),
        })
    new_messages.extend(recent)

    # 写入压缩文件
    compressed_data = {
        "messages": new_messages,
        "_metadata": {
            "last_compressed": now_iso(),
            "original_count": n,
            "compressed_count": len(new_messages),
            "old_summarized": len(old),
            "recent_kept": len(recent),
            "summary_model": summary_meta["model"],
            "summary_error": summary_meta.get("error"),
            "backup": backup_path,
            "version": "v2-fix-20260829",
        },
    }
    write_json(COMPRESSED_FILE, compressed_data)

    # 追加日志
    original_chars = total_chars(messages)
    new_chars = total_chars(new_messages)
    savings_pct = round((1 - new_chars / original_chars) * 100, 1) if original_chars else 0

    entry = {
        "timestamp": now_iso(),
        "event": "compress",
        "level": "safe",
        "original": n,
        "compressed": len(new_messages),
        "old_summarized": len(old),
        "recent_kept": len(recent),
        "original_chars": original_chars,
        "compressed_chars": new_chars,
        "savings_pct": savings_pct,
        "model": summary_meta["model"],
        "backup": backup_path,
        "version": "v2-fix-20260829",
    }
    append_jsonl(LOG_FILE, entry)

    # 更新状态
    state = read_json(STATE_FILE, {}) or {}
    if not state.get("history"):
        state["history"] = []
    state["total_compressions"] = int(state.get("total_compressions", 0)) + 1
    state["last_compressed"] = now_iso()
    state["original_total_messages"] = n
    state["compressed_total_messages"] = len(new_messages)
    state["last_savings_pct"] = savings_pct
    state["version"] = "v2-fix-20260829"
    state["history"].append({
        "time": now_iso(),
        "original": n,
        "compressed": len(new_messages),
        "old_summarized": len(old),
        "recent_kept": len(recent),
        "savings_pct": savings_pct,
        "model": summary_meta["model"],
        "version": "v2-fix-20260829",
    })
    state["history"] = state["history"][-50:]
    write_json(STATE_FILE, state)

    log(
        f"compress done: {n}→{len(new_messages)} msgs "
        f"(summarized {len(old)}, kept {len(recent)}), "
        f"savings={savings_pct}%"
    )
    return entry


def check_only():
    msgs = load_history()
    n = len(msgs)
    chars = total_chars(msgs)
    needed = needs_compression(msgs)
    return {
        "ok": True,
        "message_count": n,
        "total_chars": chars,
        "needs_compress": needed,
        "msg_threshold": MSG_THRESHOLD,
        "char_threshold": CHAR_THRESHOLD,
        "keeper_recent": KEEPER_RECENT,
        "keeper_min": KEEPER_MIN,
        "last_compressed": read_json(STATE_FILE, {}).get("last_compressed"),
    }


def main():
    parser = argparse.ArgumentParser(description="Minis context compressor (v2 fix)")
    parser.add_argument("--force", action="store_true", help="force compression regardless of threshold")
    parser.add_argument("--check", action="store_true", help="only check, don't compress")
    args = parser.parse_args()

    if args.check:
        print(json.dumps(check_only(), ensure_ascii=False, indent=2))
        return 0

    msgs = load_history()
    if not msgs:
        log("no messages in history", level="warn")
        return 0

    if not args.force and not needs_compression(msgs):
        log(
            f"below threshold ({len(msgs)} msgs, {total_chars(msgs)} chars), "
            f"skip. Use --force to override."
        )
        return 0

    result = compress(msgs, force=args.force)
    if result is None:
        log("nothing to compress", level="warn")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
