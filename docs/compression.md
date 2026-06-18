# Context Compression — 上下文压缩系统

> v2.0 | 2026-06-17 | 自适应并发压缩

## 概述

模型无关的自适应上下文压缩。从当前 Minis 会话读取真实对话，自动检测可用模型生成摘要，支持多模型回退。

## 核心架构

```
minis-sessions-cli (实时会话)
         │
         ▼
  ┌──────────────┐
  │ 读取消息列表  │
  │ (最多100条)   │
  └──────────────┘
         │
         ▼
  ┌──────────────┐
  │ 自适应等级判断│
  │ light/medium/full │
  └──────────────┘
         │
         ▼
  ┌──────────────────────┐
  │ 并发模型摘要生成      │
  │ 第1波: 3路 × 30s     │
  │ 第2波: 4路 × 60s     │
  │ 谁先返回用谁           │
  └──────────────────────┘
         │
         ▼
  ┌──────────────┐
  │ 保存摘要 +    │
  │ 更新状态      │
  └──────────────┘
```

## 压缩等级

| 等级 | 触发 (token/窗口%) | 触发 (消息数) | 保留最近 | 摘要长度 |
|------|-------------------|---------------|---------|---------|
| light | >30% 窗口 | >30 条 | 10 条 | 600 tokens |
| medium | >50% 窗口 | >60 条 | 6 条 | 400 tokens |
| full | >75% 窗口 | >120 条 | 3 条 | 200 tokens |

### 窗口感知

不同模型触发阈值不同:
- **DeepSeek V4 Flash/Pro (1M)**: 到 30 万 token 才 light
- **128K 模型**: 到 3.8 万 token 即 light

## 模型优先级

```
第1波 (3路并发, 30s 超时):
  deepseek-v4-flash ─┐
  deepseek-v4-pro ───┤→ 谁先返回用谁
  deepseek-chat ─────┘

第2波 (4路并发, 60s 超时, 仅第1波全失败):
  ark-code-latest ─┐
  agnes-2.0-flash ─┤
  sensenova ───────┤→ 谁先返回用谁
  volc-chat ───────┘
```

典型耗时: **5-15 秒** (之前串行 >120 秒)

## v1 → v2 变更

| 维度 | v1 | v2 |
|------|----|----|
| 数据源 | 静态 `chat_history.json` (6条假数据) | `minis-sessions-cli` 实时会话 |
| 模型调用 | 串行 (一个失败等下一个) | 并发 (3+4路同时) |
| 等级判断 | 仅按消息数 | token 估算 + 消息数 |
| 窗口感知 | 无 | 1M vs 128K 触发不同阈值 |
| 脚本 | compress.py + skill.py (冗余) | 统一 compress.py |
| 默认模型 | gpt-4o-mini (不存在) | 自动检测首选 DeepSeek V4 Flash |

## 使用

```bash
# 查看状态
python3 /var/minis/skills/context-compression/compress.py status

# 执行压缩
python3 /var/minis/skills/context-compression/compress.py

# 设置阈值
python3 /var/minis/skills/context-compression/compress.py set-threshold 30
```

## 输出文件

| 文件 | 内容 |
|------|------|
| `shared/compression_log.jsonl` | 压缩日志 (每次一条) |
| `shared/context_compression_state.json` | 状态 (总次数/历史) |
| `shared/backups/summary_YYYYMMDD_HHMMSS.txt` | 摘要原文 |
| `workspace/auto_compressor_config.json` | 触发阈值等配置 |

## Token 估算算法

```
中文字符: 每 1.5 字 ≈ 1 token
其他字符: 每 4 字 ≈ 1 token
每条消息开销: +8 tokens
```

## 注意事项

1. 摘要是**只读参考** — 不会自动回填到会话 (需用户粘贴)
2. 最多读 100 条消息 — 超长会话 (>100条) 可能丢失尾部
3. 摘要失败不会丢失数据 — 备份在 `shared/backups/`
4. DeepSeek V4 Flash 1M 窗口 — 通常不需压缩
