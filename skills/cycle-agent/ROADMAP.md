# Omni-Agent 路线图

> 当前版本 v2.0 — 完整工具链

## 当前能力

| 模块 | 成熟度 | 说明 |
|---|---|---|
| `gen-image` | ⭐⭐⭐⭐⭐ | 23 参数 / 14 风格 / 扩写 / 重试 / 对比 / 反描述 |
| `gen-video` | ⭐⭐⭐⭐ | 异步轮询 / 帧对齐 / 框架完成 |
| `scaffold + exec` | ⭐⭐⭐⭐⭐ | 6 域零配置 / 自动分析 / LLM 生成 |
| `generate` | ⭐⭐⭐⭐⭐ | 图片+视频 / --auto 一步到位 |
| `projects` | ⭐⭐⭐⭐ | 表格 / JSON / 统计 |
| `inspect` | ⭐⭐⭐⭐ | MD + HTML 双报告 |
| `MCP` | ⭐⭐⭐⭐⭐ | 27 工具 / stdio+SSE / call |
| `dev` | ⭐⭐⭐⭐⭐ | 19 子命令 / ruff / bandit / Git 工作流 / Hook 系统 |
| `tool` | ⭐⭐⭐⭐ | 12 系统工具 |
| `cu` | ⭐⭐⭐ | 需要 AccessibilityService |
| `shell` | ⭐⭐⭐⭐ | Tab 补全 / 历史 / 自然语言 |

## 已知问题

- `gen-video` API 时通时不通，出图不稳定
- `--image` 图生图未完全实测（需 API 支持 image 字段）
- 测试覆盖仅 17 个，CMD 层无直接测试
- `shell` 在非 TTY 环境 stdin 可能被吞

## 不做

- 后台自主探索（Minis 平台不支持 agent-on-timer）
- 自动 commit（尊重用户控制）
- 伪语义搜索（无 embedding）

## 项目数据

```text
63 次提交 / 7000 行 / 10 个 Python 文件 / 17 测试
```
