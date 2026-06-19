# 全局配置与偏好

## API 提供商配置

### DeepSeek v4
- Provider Type: Anthropic
- Base URL: `https://api.deepseek.com/anthropic`
- appendV1: false
- 模型: DeepSeek V4 Flash, DeepSeek V4 Pro, DeepSeek Reasoner, DeepSeek Chat

### senseNova (商汤)
- Provider Type: OpenAI
- Base URL: `https://token.sensenova.cn`
- appendV1: true
- useResponsesAPI: false（商汤不支持 Responses API）
- 模型: sensenova-6.7-flash-lite

### Agnes AI
- Provider Type: OpenAI
- Base URL: `https://apihub.agnes-ai.com`
- appendV1: true
- API Key: `$ANGES_API_KEY`（存储在 `/var/minis/memory/env_agnes.sh`）
- 聊天模型: Agnes-2.0-Flash
- 生图模型: agnes-image-2.1-flash（API: `POST /v1/images/generations`）
- 生视频模型: agnes-video-v2.0（API: `POST /v1/videos`，异步任务）
- 图片/视频模型后台路由不支持，需用 curl 直调 API

## 媒体输出规范
- 图片和视频均下载后直接发送到对话框
- 使用 `![描述](minis://attachments/文件名)` 格式展示
- 文件保存到 `/var/minis/attachments/`
- 不要仅返回 URL 链接

## 缓存保护规则
- ❌ **禁止清理** 微信（WeChat）相关的图片和视频文件，包括 `/sdcard/tencent/MicroMsg/` 下的所有图片、视频、缓存文件
- 任何涉及文件清理/磁盘回收的操作，必须先排除微信媒体文件

## 系统规范
- 语言偏好: 中文
- 时区: Asia/Shanghai
- Shell: BusyBox ash（非 bash）
- matplotlib 必须使用 Agg 后端（`matplotlib.use('Agg')`）
- Python 科学计算包通过 `apk add py3-*` 安装（musllinux 兼容性）
- 备份清理：定期清理 `/var/minis/` 下的残留 tar.gz 和 git 目录回收空间

## 综合知识库
- 位置: `/var/minis/shared/knowledge-base/`
- 子域: `manhua/` 漫剧全流程+提示词+实战案例, `programming/` 编程全领域（前端/后端/AI-ML/DevOps/安全/移动/数据/游戏/Web3）, `design/` 设计全领域（UI-UX/AI设计工具）, `prompts/` 提示词库, `trending/` 最新动态/GitHub/前沿技术
- 使用方式: 用户提问对应领域时自动加载知识库内容

## 火山引擎
- Provider: 火山引擎 (OpenAI 协议)
- Base URL: `https://ark.cn-beijing.volces.com/api/coding`
- appendV1: true / useResponsesAPI: false
- API Key: `$VOLC_API_KEY`（存储在 `/var/minis/memory/env_volc.sh`）
- 模型: ark-code-latest（后端 glm-5.1），已加入 Agent Loop ✅
- 脚本工具: `volc-chat`（用法: `echo "内容" | volc-chat`）
- **修复记录**: 2026-06-17 — 模型条目需通过 minis-config 加入 agentLoopEntries 才能被 minis-model-use 识别
- **修复记录**: 2026-06-17 — `minis-config set` 传含冒号的 URL 会被截断，需用 JSON 编码（`json.dumps(url)`）绕过；URL 已恢复为完整值 `https://ark.cn-beijing.volces.com/api/coding`
