# Loop Engineering — Minis 集成文档

## 架构概述

```
┌─────────────────────────────────────────────────────────────┐
│                    Minis Agent (cycle-agent)                │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              Hook 系统 (hooks.json)                    │  │
│  │  UserPromptSubmit → userpromptsubmit.py               │  │
│  │    ├─ 敏感信息过滤                                     │  │
│  │    └─ 三层循环分类 (三层循环调用)                      │  │
│  └───────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    DSH Web (端口 3080)                       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              Cordis 插件系统                            │  │
│  │  loop-engineering 插件 (自动注入)                      │  │
│  │    ├─ agent/pre-step → 分类意图 + 风险等级            │  │
│  │    └─ 输出到 additionalContext                         │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 三层循环输出格式

```
[Risk Tier] 1 (标准风险 — 建议标准闭环：执行 → 验证 → 确认)
[Intent Type] optimize tags=[optimization]
[Confidence] 0.4
[Intent] 优化代码性能
[Route] skill=optimize action=edit_write keywords=('optimize', '优化', ...)
[Parallel] safe
```

## 关键文件

| 文件 | 用途 |
|------|------|
| `/var/minis/skills/loop-engineering/hooks/python/hooks.py` | 核心 CLI |
| `/var/minis/skills/cycle-agent/hooks/handlers/userpromptsubmit.py` | Minis hook 集成 |
| `/root/.dsh/profiles/web/cordis.patch.yml` | DSH cordis 配置 |
| `/root/.dsh/profiles/web/plugins/loop-engineering/` | Cordis 插件源码 |
| `/data/user/0/com.openminis.app/cache/loop-engineering/` | 持久化缓存 |

## 触发方式

### 1. Minis Agent (自动)
每次用户发消息 → cycle-agent hook → 自动运行

### 2. DSH Web (自动)
用户发送消息 → cordis guard → 自动注入 guidance

### 3. 手动触发
```bash
python3 /var/minis/workspace/loop-trigger.py "你的消息"
```

## 缓存文件

- `intent.json` — 当前意图和边界
- `evidence.json` — 工具调用历史 (120+ turns)
- `audit.log` — 审计日志
