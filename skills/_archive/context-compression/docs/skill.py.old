#!/usr/bin/env python3
"""
Minis 上下文压缩 Skill - 主处理脚本
被 SKILL.md 中的指令调用

用法：
  python3 context_compression_skill.py compress [--api-key KEY] [--model MODEL]
  python3 context_compression_skill.py status
  python3 context_compression_skill.py set-threshold N
  python3 context_compression_skill.py reset
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# ─── 路径常量 ───────────────────────────────────────────────

SKILL_DIR = "/var/minis/skills/context-compression"
STATE_FILE = "/var/minis/shared/context_compression_state.json"
HISTORY_FILE = "/var/minis/shared/chat_history.json"
COMPRESSED_FILE = "/var/minis/shared/chat_history_compressed.json"
BACKUP_DIR = "/var/minis/shared/backups"
LOG_FILE = "/var/minis/shared/compression_log.jsonl"
CONFIG_FILE = "/var/minis/workspace/auto_compressor_config.json"

# ─── 默认配置 ───────────────────────────────────────────────

DEFAULT_CONFIG = {
    "history_file": HISTORY_FILE,
    "compressed_history_file": COMPRESSED_FILE,
    "auto_trigger_count": 25,
    "keep_last": 5,
    "use_summarization": True,
    "api_key": "",
    "model": "gpt-4o-mini",
    "base_url": "https://api.openai.com/v1/chat/completions",
}


# ─── 工具函数 ───────────────────────────────────────────────

def load_json(path: str, default=None):
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return default


def save_json(path: str, data):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def estimate_tokens(text: str) -> int:
    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    other_chars = len(text) - chinese_chars
    return int(chinese_chars / 1.5 + other_chars / 4)


def estimate_message_tokens(msg: dict) -> int:
    content = msg.get("content", "")
    return estimate_tokens(content) + 5


def load_history():
    if not os.path.exists(HISTORY_FILE):
        return None
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        elif isinstance(data, dict):
            return data.get("messages", data.get("history", []))
    except (json.JSONDecodeError, KeyError):
        return None
    return None


def save_history(messages: list):
    os.makedirs(os.path.dirname(HISTORY_FILE) or '.', exist_ok=True)
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump({
            "messages": messages,
            "_metadata": {
                "last_updated": datetime.now().isoformat(),
                "message_count": len(messages)
            }
        }, f, ensure_ascii=False, indent=2)


def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
        for key, value in DEFAULT_CONFIG.items():
            if key not in config:
                config[key] = value
        return config
    save_config(DEFAULT_CONFIG.copy())
    return DEFAULT_CONFIG.copy()


def save_config(config: dict):
    os.makedirs(os.path.dirname(CONFIG_FILE) or '.', exist_ok=True)
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "total_compressions": 0,
        "last_compressed": None,
        "original_total_messages": 0,
        "compressed_total_messages": 0,
        "history": []
    }


def save_state(state: dict):
    os.makedirs(os.path.dirname(STATE_FILE) or '.', exist_ok=True)
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def log_event(event_type: str, details: dict):
    os.makedirs(os.path.dirname(LOG_FILE) or '.', exist_ok=True)
    entry = {
        "timestamp": datetime.now().isoformat(),
        "event": event_type,
        **details
    }
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# ─── 核心压缩逻辑 ─────────────────────────────────────────────

def compress_history(config: dict) -> dict:
    """压缩对话历史"""
    messages = load_history()
    if not messages:
        return {"success": False, "error": "未找到历史文件"}
    
    original_count = len(messages)
    threshold = config.get("auto_trigger_count", 25)
    keep_last = config.get("keep_last", 5)
    use_summarization = config.get("use_summarization", True)
    api_key = config.get("api_key", "")
    
    if original_count <= threshold:
        return {
            "success": True,
            "skipped": True,
            "message": f"当前 {original_count} 条消息，未达到阈值 {threshold}，无需压缩"
        }
    
    # 备份
    backup_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs(BACKUP_DIR, exist_ok=True)
    backup_file = os.path.join(BACKUP_DIR, f"history_backup_{backup_timestamp}.json")
    save_json(backup_file, {"messages": messages, "backup_time": backup_timestamp})
    
    # 分离系统消息和聊天消息
    system_messages = [m for m in messages if m.get("role") == "system"]
    chat_messages = [m for m in messages if m.get("role") != "system"]
    
    # 分离旧消息和最近消息
    old_messages = chat_messages[:-keep_last] if len(chat_messages) > keep_last else []
    recent_messages = chat_messages[-keep_last:] if len(chat_messages) > keep_last else chat_messages[:]
    
    # 计算 token
    original_tokens = sum(estimate_message_tokens(m) for m in messages)
    recent_tokens = sum(estimate_message_tokens(m) for m in recent_messages)
    
    # 生成摘要
    summary_content = None
    if use_summarization and api_key and old_messages:
        summary_content = generate_summary(old_messages, config)
    
    # 构建压缩后的消息列表
    final_messages = system_messages[:]
    
    if summary_content:
        final_messages.append({
            "role": "system_summary",
            "content": summary_content
        })
        final_messages.append({
            "role": "system",
            "content": f"[💬 历史对话已压缩（{original_count} → {len(final_messages) + len(recent_messages)} 条，节省 {(1 - len(recent_messages)/original_count)*100:.0f}%）]"
        })
    else:
        final_messages.extend(recent_messages)
    
    # 保存压缩后的历史
    save_history(final_messages)
    
    # 更新状态
    state = load_state()
    state["total_compressions"] += 1
    state["last_compressed"] = datetime.now().isoformat()
    state["original_total_messages"] = original_count
    state["compressed_total_messages"] = len(final_messages)
    state["history"].append({
        "time": datetime.now().isoformat(),
        "original": original_count,
        "compressed": len(final_messages),
        "savings_percent": round((1 - len(final_messages) / original_count) * 100, 1)
    })
    # 只保留最近 20 次记录
    if len(state["history"]) > 20:
        state["history"] = state["history"][-20:]
    save_state(state)
    
    # 记录日志
    log_event("compress", {
        "original_count": original_count,
        "compressed_count": len(final_messages),
        "savings_percent": round((1 - len(final_messages) / original_count) * 100, 1),
        "backup_file": backup_file
    })
    
    return {
        "success": True,
        "skipped": False,
        "original_count": original_count,
        "compressed_count": len(final_messages),
        "original_tokens": original_tokens,
        "compressed_tokens": recent_tokens,
        "savings_percent": round((1 - len(final_messages) / original_count) * 100, 1),
        "backup_file": backup_file
    }


def generate_summary(messages: list, config: dict) -> str:
    """调用 LLM 生成摘要"""
    try:
        import httpx
    except ImportError:
        print("⚠️ 需要 httpx 库: pip install httpx")
        return None
    
    url = config.get("base_url", "https://api.openai.com/v1/chat/completions")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {config['api_key']}",
    }
    
    # 构建摘要 prompt
    conversation = []
    for m in messages[:50]:
        role_label = "用户" if m["role"] == "user" else "助手"
        content = str(m.get("content", ""))[:500]
        conversation.append(f"[{role_label}]: {content}")
    
    old_text = "\n".join(conversation)
    token_count = estimate_tokens(old_text)
    
    payload = {
        "model": config.get("model", "gpt-4o-mini"),
        "messages": [
            {"role": "system", "content": "你是一个专业的对话摘要助手。请简洁地总结对话的关键信息。"},
            {"role": "user", "content": f"""请总结以下对话的关键信息：
要求：
1. 控制在 400 tokens 以内
2. 保留用户身份、偏好、重要决定
3. 保留达成的结论和待办事项
4. 用中文总结

原始对话（约 {token_count} tokens）：
{old_text}

摘要："""},
        ],
        "max_tokens": 1000,
        "temperature": 0.3,
    }
    
    try:
        resp = httpx.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"❌ API 调用失败: {e}")
        return None


# ─── 命令处理 ───────────────────────────────────────────────

def cmd_compress(api_key: str = None, model: str = None):
    """执行压缩"""
    config = load_config()
    
    if api_key:
        config["api_key"] = api_key
        save_config(config)
    
    if model:
        config["model"] = model
    
    result = compress_history(config)
    
    if result["success"]:
        if result.get("skipped"):
            print(f"✅ {result['message']}")
        else:
            print(f"✅ 压缩完成!")
            print(f"   原始消息: {result['original_count']} 条")
            print(f"   压缩后: {result['compressed_count']} 条")
            print(f"   节省: {result['savings_percent']:.1f}%")
            print(f"   备份: {result['backup_file']}")
    else:
        print(f"❌ 压缩失败: {result.get('error')}")


def cmd_status():
    """显示压缩状态"""
    state = load_state()
    messages = load_history()
    current_count = len(messages) if messages else 0
    config = load_config()
    threshold = config.get("auto_trigger_count", 25)
    
    print("📊 压缩状态:")
    print(f"   当前消息数: {current_count}")
    print(f"   触发阈值: {threshold}")
    print(f"   总压缩次数: {state['total_compressions']}")
    
    if state["last_compressed"]:
        print(f"   上次压缩: {state['last_compressed']}")
        print(f"   压缩比例: {state['compressed_total_messages']} / {state['original_total_messages']}")
    
    if state["history"]:
        print(f"\n📜 最近压缩记录:")
        for h in state["history"][-5:]:
            print(f"   {h['time']}: {h['original']} → {h['compressed']} ({h['savings_percent']:.1f}%)")


def cmd_set_threshold(value: int):
    """设置触发阈值"""
    config = load_config()
    config["auto_trigger_count"] = value
    save_config(config)
    print(f"✅ 阈值已设置为 {value} 条消息")


def cmd_reset():
    """重置状态"""
    state = {
        "total_compressions": 0,
        "last_compressed": None,
        "original_total_messages": 0,
        "compressed_total_messages": 0,
        "history": []
    }
    save_state(state)
    print("✅ 状态已重置")


# ─── 主入口 ───────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  python3 context_compression_skill.py compress [--api-key KEY] [--model MODEL]")
        print("  python3 context_compression_skill.py status")
        print("  python3 context_compression_skill.py set-threshold N")
        print("  python3 context_compression_skill.py reset")
        return
    
    command = sys.argv[1]
    
    if command == "compress":
        api_key = None
        model = None
        args = sys.argv[2:]
        i = 0
        while i < len(args):
            if args[i] == "--api-key" and i + 1 < len(args):
                api_key = args[i + 1]
                i += 2
            elif args[i] == "--model" and i + 1 < len(args):
                model = args[i + 1]
                i += 2
            else:
                i += 1
        cmd_compress(api_key, model)
    
    elif command == "status":
        cmd_status()
    
    elif command == "set-threshold":
        if len(sys.argv) < 3:
            print("❌ 请指定阈值: python3 context_compression_skill.py set-threshold 30")
            return
        try:
            value = int(sys.argv[2])
            cmd_set_threshold(value)
        except ValueError:
            print("❌ 阈值必须是数字")
    
    elif command == "reset":
        cmd_reset()
    
    else:
        print(f"❌ 未知命令: {command}")


if __name__ == "__main__":
    main()
