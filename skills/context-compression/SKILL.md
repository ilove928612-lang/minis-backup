---
name: context-compression
description: "Use when the user says: 压缩对话/压缩历史/节省上下文/压缩状态/context compression. Automatically detects available models, runs concurrent summarization with fallback chain, adapts compression level (light/medium/full) based on context window usage."
---

# Context Compression Skill — 统一自适应压缩

## 概述
从当前 Minis 会话读取真实对话，自动检测可用模型生成摘要。
与旧的假文件系统不同，现在直接读取 `minis-sessions-cli` 的实时会话数据。

## 使用方法

### 查看压缩状态
```bash
python3 /var/minis/skills/context-compression/compress.py status
```

### 执行压缩
```bash
python3 /var/minis/skills/context-compression/compress.py
```

### 设置触发阈值
```bash
python3 /var/minis/skills/context-compression/compress.py set-threshold 30
```

### 重置统计
```bash
python3 /var/minis/skills/context-compression/compress.py reset
```

## 压缩等级（自动选择）

| 等级 | 触发条件 | 保留最近 | 摘要长度 |
|------|---------|---------|---------|
| light | >30% 窗口 or >30条 | 10条 | 600 tokens |
| medium | >50% 窗口 or >60条 | 6条 | 400 tokens |
| full | >75% 窗口 or >120条 | 3条 | 200 tokens |

## 模型优先级
1. DeepSeek V4 Flash → V4 Pro → DeepSeek Chat → ark-code-latest → Agnes → senseNova → 火山引擎

## 修复记录 (2026-06-17)
- ❌ 原来的压缩读的是死文件 `chat_history.json`（只有 6 条假数据），不反映真实对话
- ✅ 现在读 `minis-sessions-cli` 的实时会话数据
- ❌ 原来的脚本有两份冗余（compress.py + skill.py）
- ✅ 统一为 compress.py

## 文件
- `compress.py` — 主脚本
- `config` — `/var/minis/workspace/auto_compressor_config.json`
- `state` — `/var/minis/shared/context_compression_state.json`
- `logs` — `/var/minis/shared/compression_log.jsonl`
