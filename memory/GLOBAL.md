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

## 系统规范
- 语言偏好: 中文
- 时区: Asia/Shanghai
- Shell: BusyBox ash（非 bash）
- matplotlib 必须使用 Agg 后端（`matplotlib.use('Agg')`）
- Python 科学计算包通过 `apk add py3-*` 安装（musllinux 兼容性）
- 备份清理：定期清理 `/var/minis/` 下的残留 tar.gz 和 git 目录回收空间
