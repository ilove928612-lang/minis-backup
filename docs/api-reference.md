# API 参考

> 可用模型、CLI 工具、环境变量

## 模型 API

### minis-model-use

```bash
# 列出所有可用模型
minis-model-use list

# 调用模型
minis-model-use run --model <model_id> --input <json_file> --output <output_file>
minis-model-use run --model ark-code-latest --input /tmp/input.json --output /tmp/out.txt
```

### 生图 (Agnes)

```bash
# 需用 curl 直调 (minis-model-use 路由不支持)
source /var/minis/memory/env_agnes.sh
curl -s -H "Authorization: Bearer $ANGES_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"agnes-image-2.1-flash","prompt":"描述","size":"1024x768"}' \
  https://apihub.agnes-ai.com/v1/images/generations
```

### 生视频 (Agnes)

```bash
# 异步任务 — 先创建再查询
source /var/minis/memory/env_agnes.sh
# 1) 创建任务
TASK_ID=$(curl -s -H "Authorization: Bearer $ANGES_API_KEY" \
  -d '{"model":"agnes-video-v2.0","prompt":"描述"}' \
  https://apihub.agnes-ai.com/v1/videos | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
# 2) 轮询结果
curl -s -H "Authorization: Bearer $ANGES_API_KEY" \
  "https://apihub.agnes-ai.com/v1/videos/$TASK_ID"
```

### volc-chat (火山引擎)

```bash
echo "你的问题" | volc-chat
```

## CLI 工具 (19个)

### Android CLI

| 工具 | 用途 | 示例 |
|------|------|------|
| `android-alarm` | 系统闹钟 | `schedule 08:00 --label "check"` |
| `android-calendar` | 日历读写 | `list --start 2026-06-01` |
| `android-clipboard` | 剪贴板 | `get / set "text"` |
| `android-contacts` | 联系人 | `search "name"` |
| `android-device` | 设备信息 | `all / info / battery / storage` |
| `android-location` | 定位 | `current` |
| `android-notification` | 通知 | `send --title "T"` / `list` |
| `android-open` | 打开URL | `https://...` / `tel:` / `mailto:` |
| `android-photos` | 照片库 | `list / stats` |
| `android-player` | 音频播放 | `play session path` |
| `android-speak` | TTS 朗读 | `"text" --rate 1.0` |
| `android-speech` | 语音转文字 | `listen --timeout 30` |
| `android-weather` | 天气 | `<lat> <lon>` |
| `android-shizuku-cli` | 系统命令 | `exec "pm list packages"` |
| `android-a11y-cli` | UI自动化 | `ui dump / tap / swipe` |

### Minis CLI

| 工具 | 用途 | 示例 |
|------|------|------|
| `minis-open` | 应用内预览 | `file / url` |
| `minis-sessions-cli` | 会话管理 | `list / search / messages --id X` |
| `minis-model-use` | 模型调用 | `list / run --model X` |
| `minis-config` | 配置管理 | `get / set / audit-list` |

## 环境变量

| 变量 | 用途 | 存储位置 |
|------|------|---------|
| `ANGES_API_KEY` | Agnes API Key | `memory/env_agnes.sh` |
| `VOLC_API_KEY` | 火山引擎 API Key | `memory/env_volc.sh` |
| `MINIS_CHAT_SESSION_ID` | 当前会话ID | 系统注入 |

## 常用端点

| Provider | 路径 |
|----------|------|
| DeepSeek | `https://api.deepseek.com/anthropic/messages` |
| senseNova | `https://token.sensenova.cn/v1/chat/completions` |
| Agnes (聊天) | `https://apihub.agnes-ai.com/v1/chat/completions` |
| Agnes (生图) | `https://apihub.agnes-ai.com/v1/images/generations` |
| Agnes (生视频) | `https://apihub.agnes-ai.com/v1/videos` |
| 火山引擎 | `https://ark.cn-beijing.volces.com/api/coding/v1/chat/completions` |
