# 配置指南

> API 配置、模型路由、Provider 管理

## API 提供商

### DeepSeek v4 (Anthropic 协议)

| 字段 | 值 |
|------|-----|
| Provider Type | Anthropic |
| Base URL | `https://api.deepseek.com/anthropic` |
| appendV1 | ❌ false |
| 模型 | DeepSeek V4 Flash, V4 Pro, Reasoner, Chat |

- DeepSeek V4 Flash: **1M 上下文窗口** — 最适合摘要/压缩/长文档
- DeepSeek V4 Pro: **1M 上下文窗口** — 设计/创意任务
- DeepSeek Reasoner: **128K 上下文** — 编程/推理/安全审查
- DeepSeek Chat: **128K 上下文** — 通用聊天

### senseNova (商汤)

| 字段 | 值 |
|------|-----|
| Provider Type | OpenAI |
| Base URL | `https://token.sensenova.cn` |
| appendV1 | ✅ true |
| useResponsesAPI | ❌ **必须 false** (商汤不支持 Responses API) |
| 模型 | sensenova-6.7-flash-lite |

### Agnes AI (聊天/生图/生视频)

| 字段 | 值 |
|------|-----|
| Provider Type | OpenAI |
| Base URL | `https://apihub.agnes-ai.com` |
| appendV1 | ✅ true |

**三个模型**:
- `Agnes-2.0-Flash` — 聊天 (标准 chat/completions)
- `agnes-image-2.1-flash` — 生图 (`POST /v1/images/generations`)
- `agnes-video-v2.0` — 生视频 (`POST /v1/videos`, 异步)

**⚠️ 图片/视频模型后台路由不支持 minis-model-use，需用 curl 直调 API。**

### 火山引擎 (Coding Plan)

| 字段 | 值 |
|------|-----|
| Provider Type | OpenAI |
| Base URL | `https://ark.cn-beijing.volces.com/api/coding` |
| appendV1 | ✅ true |
| useResponsesAPI | ❌ false |
| 模型 | ark-code-latest (后端 glm-5.1) |

**环境变量**: `VOLC_API_KEY` (存储在 `memory/env_volc.sh`)

**备选调用**: `echo "内容" | volc-chat` (直接调 /v3 端点)

## 环境变量管理

API Key 统一存储在 `/var/minis/memory/env_*.sh`:

| 文件 | 变量 | 用途 |
|------|------|------|
| `env_agnes.sh` | `ANGES_API_KEY` | Agnes 聊天/生图/生视频 |
| `env_volc.sh` | `VOLC_API_KEY` | 火山引擎 Coding Plan |

创建新 Key: [设置 VOLC_API_KEY](minis://settings/environments?create_key=VOLC_API_KEY)

## 模型配置陷阱与修复

### 陷阱 1: minis-config URL 截断

**问题**: `minis-config set` 传含冒号的 URL 会被截断。

```bash
# ❌ 截断 — 存成 "https"
minis-config set "providers.X.customBaseURL" "https://ark.cn-beijing.volces.com/api/coding"

# ✅ 正确 — 用 JSON 编码
python3 -c "
import json, subprocess
subprocess.run(['minis-config','set','providers.X.customBaseURL',
  json.dumps('https://ark.cn-beijing.volces.com/api/coding')])
"
```

### 陷阱 2: 模型未入 Agent Loop

**问题**: 模型创建了但 `minis-model-use` 找不到。

**修复**: 
```bash
minis-config set defaults.agentLoopEntries.append '<entry_id>'
```

### 陷阱 3: 模型不在 Default Models 分组

**问题**: Chat UI 报 400，但 API 直调通。

**修复**: [设置 → 模型分组](minis://settings/model-groups) → 展开 Default Models → 添加模型

## Provider 管理

当前 6 个 Provider:

| Provider | URL | 状态 |
|----------|-----|------|
| senseNova | `https://token.sensenova.cn` | ✅ |
| agnes image | `https://apihub.agnes-ai.com` | ✅ |
| agnes video | `https://apihub.agnes-ai.com` | ✅ |
| agnes | `https://apihub.agnes-ai.com` | ✅ |
| DeepSeek v4 | `https://api.deepseek.com/anthropic` | ✅ |
| 火山引擎 | `https://ark.cn-beijing.volces.com/api/coding` | ✅ |

## 模型当前状态

| 模型 | Provider | 窗口 | 能力 |
|------|----------|------|------|
| deepseek-v4-flash | DeepSeek v4 | 1M | 文本输入/输出 |
| deepseek-v4-pro | DeepSeek v4 | 1M | 文本输入/输出 |
| deepseek-chat | DeepSeek v4 | 128K | 文本输入/输出 |
| deepseek-reasoner | DeepSeek v4 | 128K | 文本输入/输出 |
| sensenova-6.7-flash-lite | senseNova | 128K* | 文本输入/输出 |
| agnes-2.0-flash | Agnes | 128K* | 文本输入/输出 |
| agnes-image-2.1-flash | Agnes | — | 图像输入/输出 |
| agnes-video-v2.0 | Agnes | — | 图像/视频输入/输出 |
| ark-code-latest | 火山引擎 | 128K* | 文本输入/输出 |

*未确认，按默认 128K 处理
