#!/usr/bin/env python3
"""
统一上下文压缩 — 从当前 Minis 会话读取真实对话
自动检测可用模型，支持回退链，根据上下文窗口动态调整策略

用法:
  python3 compress.py                     # 自动压缩当前会话
  python3 compress.py status              # 查看压缩状态
  python3 compress.py set-threshold 30    # 设置触发阈值
  python3 compress.py reset               # 重置统计
"""

import json, os, sys, subprocess, time
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# ─── 路径 ───────────────────────────────────────────────────
SKILL_DIR = Path("/var/minis/skills/context-compression")
STATE_FILE = Path("/var/minis/shared/context_compression_state.json")
BACKUP_DIR = Path("/var/minis/shared/backups")
LOG_FILE = Path("/var/minis/shared/compression_log.jsonl")
CONFIG_FILE = Path("/var/minis/workspace/auto_compressor_config.json")

# ─── 模型上下文参考 ───────────────────────────────────
MODEL_CONTEXT = {
    "deepseek-v4-flash": 1_000_000,
    "deepseek-v4-pro": 1_000_000,
    "deepseek-chat": 128_000,
    "deepseek-reasoner": 128_000,
    "sensenova-6.7-flash-lite": 128_000,
    "agnes-2.0-flash": 128_000,
    "agnes-image-2.1-flash": 128_000,
    "ark-code-latest": 128_000,
}

LEVEL_LIGHT_PCT = 0.30
LEVEL_MEDIUM_PCT = 0.50
LEVEL_FULL_PCT = 0.75

DEFAULT_CONFIG = {
    "auto_trigger_count": 30,
    "keep_last_light": 10,
    "keep_last_medium": 6,
    "keep_last_full": 3,
    "use_summarization": True,
    "summary_max_tokens": 800,
}

SESSION_ID = os.environ.get("MINIS_CHAT_SESSION_ID", "")

# ─── 工具函数 ───────────────────────────────────────────────

def load_json(path, default=None):
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    return default

def save_json(path, data):
    p = Path(path) if isinstance(path, str) else path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    chinese = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    other = len(text) - chinese
    return int(chinese / 1.5 + other / 4)

def load_config():
    if CONFIG_FILE.exists():
        config = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
        for k, v in DEFAULT_CONFIG.items():
            config.setdefault(k, v)
        return config
    save_config(DEFAULT_CONFIG.copy())
    return DEFAULT_CONFIG.copy()

def save_config(config: dict):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding='utf-8')

def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding='utf-8'))
    return {"total_compressions": 0, "last_compressed": None,
            "original_total_messages": 0, "compressed_total_messages": 0, "history": []}

def save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')

def log_event(event_type: str, details: dict):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps({"timestamp": datetime.now().isoformat(),
                "event": event_type, **details}, ensure_ascii=False) + "\n")

# ─── 从当前会话拉取消息 ───────────────────────────────────

def get_session_messages() -> list:
    """从当前 Minis 会话分页拉取全部真实消息"""
    if not SESSION_ID:
        return None
    all_msgs = []
    offset = 0
    max_fetch = 500  # 最多取 500 条做摘要 (节约时间)
    timeout_remaining = 90

    try:
        while offset < max_fetch and timeout_remaining > 0:
            t0 = time.time()
            result = subprocess.run(
                ["minis-sessions-cli", "messages", "--id", SESSION_ID,
                 "--limit", "50", "--offset", str(offset)],
                capture_output=True, text=True, timeout=min(20, timeout_remaining)
            )
            if result.returncode != 0:
                break
            raw = result.stdout
            start = raw.index('{')
            data = json.loads(raw[start:])
            inner = data.get("data") or data
            msgs = inner.get("messages", [])
            total = inner.get("total", 0)

            all_msgs.extend(msgs)

            if len(msgs) == 0 or len(all_msgs) >= min(max_fetch, total):
                break

            offset += len(msgs)
            elapsed = time.time() - t0
            timeout_remaining -= elapsed

    except Exception:
        pass

    return all_msgs if all_msgs else None

# ─── 模型检测 ───────────────────────────────────────────────

def get_available_models():
    try:
        result = subprocess.run(
            ["minis-model-use", "list"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            return json.loads(result.stdout).get("models", [])
    except: pass
    return []

def get_context_window(model_id: str) -> int:
    return MODEL_CONTEXT.get(model_id, 128_000)

def estimate_used_tokens(messages: list) -> int:
    total = 0
    for m in messages:
        content = str(m.get("content") or m.get("text", ""))
        total += estimate_tokens(content) + 8
    return total

def get_summary_model_priority():
    """获取所有可用的摘要模型（按优先级排序）"""
    models = get_available_models()
    if not models:
        return []
    preferred = ["deepseek-v4-flash", "deepseek-v4-pro", "deepseek-chat",
                  "ark-code-latest",
                  "agnes-2.0-flash", "sensenova-6.7-flash-lite", "deepseek-reasoner"]
    available = {m["model_id"] for m in models}
    result = []
    for mid in preferred:
        if mid in available:
            result.append(mid)
    return result

def _call_model(mid: str, input_file: str, timeout: int = 60) -> tuple:
    """调用单个模型做摘要，返回 (text, model_id) 或 (None, error)"""
    try:
        output_file = f"/tmp/compress_out_{mid.replace('-','_')}.txt"
        result = subprocess.run(
            ["minis-model-use", "run", "--model", mid,
             "--input", input_file, "--output", output_file],
            capture_output=True, text=True, timeout=timeout
        )
        if result.returncode != 0:
            return (None, f"{mid} exit={result.returncode}")
        outpath = Path(output_file)
        if not outpath.exists():
            return (None, f"{mid} no output")
        text = outpath.read_text(encoding='utf-8').strip()
        if text:
            return (text, mid)
        return (None, f"{mid} empty")
    except subprocess.TimeoutExpired:
        return (None, f"{mid} timeout")
    except Exception as e:
        return (None, f"{mid} {type(e).__name__}")

def _call_volc(prompt: str, timeout: int = 45) -> tuple:
    """用 volc-chat 回退"""
    try:
        result = subprocess.run(
            ["volc-chat"], input=prompt.encode(),
            capture_output=True, text=True, timeout=timeout
        )
        if result.returncode == 0 and result.stdout.strip():
            return (result.stdout.strip(), "ark-code-latest (volc-chat)")
    except: pass
    return (None, "volc-chat failed")

# ─── 生成摘要（并发） ──────────────────────────────────

def generate_summary(messages: list, config: dict, level: str = "medium"):
    model_ids = get_summary_model_priority()
    if not model_ids:
        return (None, "无可用模型")

    # 构建对话文本
    lines = []
    for m in messages[:80]:
        role = {"user": "用户", "assistant": "助手", "system": "系统"}.get(
            m.get("role", ""), m.get("role", "未知"))
        content = str(m.get("content") or m.get("text", ""))[:400]
        lines.append(f"[{role}]: {content}")
    conv_text = "\n".join(lines)

    token_est = estimate_tokens(conv_text)
    if token_est < 10:
        return (None, "对话太短")

    level_specs = {
        "full":  ("极度简洁，只保留用户核心身份/偏好、最终决定/结论、唯一重要的待办事项。控制在200 tokens以内。", 200),
        "light": ("较详细地保留用户身份偏好、关键讨论、决定结论、待办事项。控制在600 tokens以内。", 600),
    }
    summary_req, keep_req = level_specs.get(level,
        ("保留用户身份偏好、重要讨论、决定结论、待办事项。控制在400 tokens以内。", 400))
    max_tokens = min(config.get("summary_max_tokens", 800), keep_req + 100)

    prompt = f"""总结以下对话。{summary_req}

对话（约 {token_est} tokens）：
{conv_text}

摘要："""

    input_data = {
        "messages": [
            {"role": "system", "content": "你是一个专业的对话摘要工具。简洁、准确、保留关键信息。"},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": max_tokens,
        "temperature": 0.3
    }
    input_file = "/tmp/compress_input.json"
    save_json(input_file, input_data)

    # ── 并发尝试 ──
    # 先快速试前 3 个优先级模型（各 30s 超时）
    fast_models = model_ids[:3]
    with ThreadPoolExecutor(max_workers=len(fast_models)) as ex:
        futures = {ex.submit(_call_model, mid, input_file, 30): mid for mid in fast_models}
        for fut in as_completed(futures, timeout=35):
            text, tag = fut.result()
            if text:
                return (text, tag)

    # 快速模型没成 → 试全部（含 volc-chat），各 60s
    all_models = model_ids[3:] + model_ids[:3]  # 把没试过的放前面
    all_tasks = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for mid in all_models:
            all_tasks.append(ex.submit(_call_model, mid, input_file, 60))
        all_tasks.append(ex.submit(_call_volc, prompt, 45))
        for fut in as_completed(all_tasks, timeout=65):
            text, tag = fut.result()
            if text:
                return (text, tag)

    return (None, "所有模型尝试失败")

def determine_compression_level(messages: list, active_model_id: str = None) -> str:
    count = len(messages)
    ctx = get_context_window(active_model_id) if active_model_id else 128_000
    est = estimate_used_tokens(messages)
    pct = est / ctx if ctx > 0 else 0

    if est > ctx * LEVEL_FULL_PCT or count > 120:
        return "full"
    elif est > ctx * LEVEL_MEDIUM_PCT or count > 60:
        return "medium"
    elif est > ctx * LEVEL_LIGHT_PCT or count > 30:
        return "light"
    return None

# ─── 核心压缩 ──────────────────────────────────────

def compress_history():
    config = load_config()
    messages = get_session_messages()
    if not messages:
        return {"success": False, "error": "无法读取当前会话消息。\n请确保：1) 在对话中运行此命令 2) 会话 ID 可用"}

    msg_count = len(messages)
    models = get_available_models()
    active_model_id = models[0]["model_id"] if models else None

    level = determine_compression_level(messages, active_model_id)

    if not level:
        if msg_count <= config.get("auto_trigger_count", 30):
            return {"success": True, "skipped": True,
                    "message": f"当前 {msg_count} 条消息，未达到阈值 {config['auto_trigger_count']}，无需压缩"}
        level = "light"

    keep_map = {"light": config.get("keep_last_light", 10),
                "medium": config.get("keep_last_medium", 6),
                "full": config.get("keep_last_full", 3)}
    keep_last = keep_map.get(level, 6)

    # 备份当前会话摘要（存到 backup 目录供参考）
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    # 分离最近消息和旧消息
    recent_msgs = messages[-keep_last:] if len(messages) > keep_last else messages[:]
    old_msgs = messages[:-keep_last] if len(messages) > keep_last else []

    orig_tokens = estimate_used_tokens(messages)
    recent_tokens = estimate_used_tokens(recent_msgs)

    # 生成摘要
    summary, model_used = None, None
    if config["use_summarization"] and old_msgs:
        summary, model_used = generate_summary(old_msgs, config, level)

    result_detail = {
        "success": True, "skipped": False, "level": level,
        "model_used": model_used or "none",
        "original_count": msg_count, "kept_last": keep_last,
        "original_tokens": orig_tokens, "compressed_tokens": recent_tokens,
    }

    # 保存摘要到文件供参考
    if summary and summary.strip():
        summary_file = BACKUP_DIR / f"summary_{ts}.txt"
        summary_file.write_text(summary, encoding='utf-8')
        result_detail["summary_file"] = str(summary_file)
        result_detail["summary_preview"] = summary[:200] + "..." if len(summary) > 200 else summary
        result_detail["savings_percent"] = round((1 - keep_last / msg_count) * 100, 1)
    else:
        result_detail["summary_preview"] = f"摘要生成失败 ({model_used})"

    # 更新状态
    state = load_state()
    state["total_compressions"] += 1
    state["last_compressed"] = datetime.now().isoformat()
    state["original_total_messages"] = msg_count
    state["compressed_total_messages"] = keep_last
    state["history"].append({
        "time": datetime.now().isoformat(),
        "level": level,
        "model": model_used or "N/A",
        "original": msg_count,
        "kept": keep_last,
        "savings_pct": round((1 - keep_last / msg_count) * 100, 1) if summary else 0
    })
    if len(state["history"]) > 30:
        state["history"] = state["history"][-30:]
    save_state(state)

    log_event("compress", {
        "level": level, "original": msg_count, "kept": keep_last,
        "savings_pct": round((1 - keep_last / msg_count) * 100, 1) if summary else 0,
        "model": model_used or "none"
    })

    return result_detail

# ─── 命令处理 ───────────────────────────────────────────────

def cmd_compress():
    result = compress_history()
    if not result["success"]:
        print(f"❌ 压缩失败: {result.get('error')}")
        return

    if result.get("skipped"):
        print(f"✅ {result['message']}")
        return

    print(f"📦 会话压缩报告 (等级: {result['level']})")
    print(f"   原始: {result['original_count']} 条消息")
    print(f"   保留最近: {result['kept_last']} 条")
    print(f"   摘要模型: {result['model_used']}")
    print(f"   Token: {result['original_tokens']} → {result['compressed_tokens']}")
    print(f"   节省: {result['savings_percent']}%")
    print()

    if result.get("summary_preview"):
        print("📝 摘要预览:")
        print(f"   {result['summary_preview']}")
    if result.get("summary_file"):
        print(f"\n💾 完整摘要已保存: {result['summary_file']}")

    print()
    print("💡 提示: 摘要内容已保存到备份目录，你可以粘贴到对话中作为上下文")

def cmd_status():
    state = load_state()
    messages = get_session_messages()
    n = len(messages) if messages else 0
    config = load_config()
    models_available = get_available_models()
    active_id = models_available[0]["model_id"] if models_available else "?"
    ctx = get_context_window(active_id)
    est = estimate_used_tokens(messages) if messages else 0
    level = determine_compression_level(messages, active_id) if messages else None

    print("📊 压缩状态")
    print(f"  当前会话: {SESSION_ID[:20] if SESSION_ID else 'N/A'}...")
    print(f"  消息数: {n} 条")
    print(f"  估计 token: {est} (窗口: {ctx})")
    print(f"  建议等级: {level or '无需压缩'}")
    print(f"  触发阈值: {config['auto_trigger_count']} 条")
    print(f"  总压缩次数: {state['total_compressions']}")

    if state["last_compressed"]:
        print(f"  上次压缩: {state['last_compressed']}")
    if state["history"]:
        print(f"\n📜 最近记录:")
        for h in state["history"][-5:]:
            lvl = h.get("level", "?")
            m = h.get("model", "?")[:20]
            sp = h.get('savings_pct') or h.get('savings_percent') or h.get('savings', 0)
            orig = h.get('original', '?')
            kept = h.get('kept') or h.get('compressed', orig)
            print(f"  [{lvl}] {orig}→保留{kept} (省{sp}%) 模型:{m}  {h['time'][:19]}")
    if not SESSION_ID:
        print("\n⚠️ 未检测到会话 ID，请在对话中运行此命令")

def cmd_set_threshold(v: int):
    c = load_config()
    c["auto_trigger_count"] = max(5, v)
    save_config(c)
    print(f"✅ 阈值设为 {c['auto_trigger_count']} 条")

def cmd_reset():
    save_state({"total_compressions": 0, "last_compressed": None,
                "original_total_messages": 0, "compressed_total_messages": 0, "history": []})
    print("✅ 状态已重置")

def main():
    if len(sys.argv) < 2:
        return cmd_compress()
    cmd = sys.argv[1]
    if cmd == "compress": cmd_compress()
    elif cmd == "status": cmd_status()
    elif cmd == "set-threshold":
        if len(sys.argv) < 3: print("❌ 需要数字"); return
        cmd_set_threshold(int(sys.argv[2]))
    elif cmd == "reset": cmd_reset()
    else: print(f"❌ 未知命令: {cmd}")

if __name__ == "__main__":
    main()
