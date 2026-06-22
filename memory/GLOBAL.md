# 全局偏好

## 输出规范
- 图片/音视频: `![描述](minis://attachments/文件名)` 直发，不返回 URL
- 非媒体文件: Markdown link 形式

## 缓存保护
- ❌ **禁止清理** 微信（WeChat）相关文件（`/sdcard/tencent/MicroMsg/`）

## 系统约束
- Shell: Bash（可通过 `bash -c '...'` 使用 globstar/数组/大括号扩展）
- matplotlib 必须 `use('Agg')`
- Python 包优先 `apk add py3-*`（musllinux 兼容性差）
- 时区: Asia/Shanghai
- 语言: 中文

## 知识库
- `/var/minis/shared/knowledge-base/` — 提问对应领域时运行 `python3 /var/minis/shared/knowledge-base/kb.py <关键词>` 检索
- 子域: manhua/programming/design/prompts/trending
- `agency-agents/` — 67 个 AI 角色定义（engineering/security/testing/design/project-management）

## 开发安全铁律
- **不直接改**：任何功能先在独立模块写好测试，通过后再接入本体
- **不断网**：改动不能导致 API 调用链中断或本体不可运行
- **不崩溃**：本体核心路径要保守、可回滚，不能改到只能靠电脑修复
