#!/usr/bin/env python3
"""
Minis 上下文压缩 - 使用 minis-model-use 调用 agnes 模型
不需要 API key，直接通过 Minis 内置模型接口
"""

import json
import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# ─── 路径 ───────────────────────────────────────────────────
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
    "auto_trigger_count": 15,
    "keep_last": 5,
    "use_summarization": True,
    "model": "agnes-2.0-flash",
    "base_url": "https://apihub.agnes-ai.com/v1",
}

# ─── 工具函数 ───────────────────────────────────────────────

def load_json(path, default=None):
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return default

def save_json(path, data):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def estimate_tokens(text: str) -> int:
    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    other_chars = len(text) - chinese_chars
    return int(chinese_chars / 1.5 + other_chars / 4)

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

# ─── 核心：调用 minis-model-use 生成摘要 ──────────────────────

def generate_summary_with_minis(messages: list, config: dict) -> str:
    """
    用 minis-model-use 调用 agnes-2.0-flash 生成对话摘要
    不需要 API key
    """
    # 构建对话文本
    conversation_lines = []
    for m in messages[:100]:  # 最多处理 100 条
        role = m.get("role", "unknown")
        content = str(m.get("content", ""))
        
        if role == "system":
            continue
        elif role == "user":
            conversation_lines.append(f"【用户】：{content[:300]}")
        elif role == "assistant":
            conversation_lines.append(f"【助手】：{content[:300]}")
        else:
            conversation_lines.append(f"【{role}】：{content[:300]}")
    
    old_text = "\n".join(conversation_lines)
    token_count = estimate_tokens(old_text)
    
    if token_count < 10:
        return None  # 太短，不需要摘要
    
    # 构建 minis-model-use 的输入文件
    input_file = "/tmp/compress_input.json"
    summary_prompt = f"""请总结以下对话的关键信息：

要求：
1. 控制在 400 tokens 以内
2. 保留用户身份、偏好、重要决定
3. 保留达成的结论和待办事项
4. 用中文总结
5. 如果对话涉及技术问题，保留技术方案和结论

原始对话（约 {token_count} tokens）：
{old_text}

摘要："""

    # 准备 minis-model-use 的输入 JSON
    model_input = {
        "messages": [
            {"role": "system", "content": "你是一个专业的对话摘要助手。请简洁地总结对话的关键信息。"},
            {"role": "user", "content": summary_prompt}
        ],
        "max_tokens": 1000,
        "temperature": 0.3
    }
    
    save_json(input_file, model_input)
    
    # 调用 minis-model-use
    output_file = "/tmp/compress_summary.txt"
    model_name = config.get("model", "agnes-2.0-flash")
    
    try:
        result = subprocess.run(
            ["minis-model-use", "run", "--model", model_name, "--input", input_file, "--output", output_file],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        if result.returncode != 0:
            error_msg = result.stderr.strip()
            print(f"❌ minis-model-use 调用失败: {error_msg}")
            # 尝试输出 stdout
            if result.stdout.strip():
                print(f"   stdout: {result.stdout.strip()}")
            return None
        
        # 读取摘要
        if os.path.exists(output_file):
            with open(output_file, 'r', encoding='utf-8') as f:
                summary = f.read().strip()
            if summary:
                return summary
        
        return None
        
    except subprocess.TimeoutExpired:
        print("❌ 摘要生成超时")
        return None
    except FileNotFoundError:
        print("❌ minis-model-use 命令未找到")
        return None
    except Exception as e:
        print(f"❌ 摘要生成异常: {e}")
        return None

# ─── 核心压缩逻辑 ─────────────────────────────────────────────

def compress_history(config: dict) -> dict:
    """压缩对话历史"""
    messages = load_history()
    if not messages:
        return {"success": False, "error": "未找到历史文件"}
    
    original_count = len(messages)
    threshold = config.get("auto_trigger_count", 15)
    keep_last = config.get("keep_last", 5)
    use_summarization = config.get("use_summarization", True)
    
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
    original_tokens = sum(estimate_tokens(str(m.get("content", ""))) for m in messages)
    recent_tokens = sum(estimate_tokens(str(m.get("content", ""))) for m in recent_messages)
    
    # 生成摘要
    summary_content = None
    if use_summarization and old_messages:
        summary_content = generate_summary_with_minis(old_messages, config)
    
    # 构建压缩后的消息列表
    final_messages = system_messages[:]
    
    if summary_content:
        final_messages.append({
            "role": "user",
            "content": summary_content
        })
        final_messages.append({
            "role": "assistant",
            "content": f"[历史对话已压缩：{original_count} → {len(final_messages) + len(recent_messages)} 条]"
        })
    else:
        final_messages.append({
            "role": "user",
            "content": "[⚠️ 摘要生成失败，保留全部历史]"
        })
        final_messages.append({
            "role": "assistant",
            "content": "[请检查 minis-model-use 配置]"
        })
    
    # 保留最近消息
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
    if len(state["history"]) > 20:
        state["history"] = state["history"][-20:]
    save_state(state)
    
    # 记录日志
    log_event("compress", {
        "original_count": original_count,
        "compressed_count": len(final_messages),
        "savings_percent": round((1 - len(final_messages) / original_count) * 100, 1),
        "backup_file": backup_file,
        "model": config.get("model", "agnes-2.0-flash")
    })
    
    return {
        "success": True,
        "skipped": False,
        "original_count": original_count,
        "compressed_count": len(final_messages),
        "original_tokens": original_tokens,
        "compressed_tokens": recent_tokens,
        "savings_percent": round((1 - len(final_messages) / original_count) * 100, 1),
        "backup_file": backup_file,
        "model": config.get("model", "agnes-2.0-flash")
    }

# ─── 命令处理 ───────────────────────────────────────────────

def cmd_compress():
    """执行压缩"""
    config = load_config()
    result = compress_history(config)
    
    if result["success"]:
        if result.get("skipped"):
            print(f"✅ {result['message']}")
        else:
            print(f"✅ 压缩完成！")
            print(f"   模型: {result.get('model', 'agnes-2.0-flash')}")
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
    threshold = config.get("auto_trigger_count", 15)
    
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
        print("  python3 compress.py compress         # 执行压缩")
        print("  python3 compress.py status           # 查看状态")
        print("  python3 compress.py set-threshold N  # 设置阈值")
        print("  python3 compress.py reset            # 重置")
        return
    
    command = sys.argv[1]
    
    if command == "compress":
        cmd_compress()
    
    elif command == "status":
        cmd_status()
    
    elif command == "set-threshold":
        if len(sys.argv) < 3:
            print("❌ 请指定阈值: python3 compress.py set-threshold 30")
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
