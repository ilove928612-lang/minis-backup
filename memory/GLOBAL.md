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
- `/var/minis/shared/api-directory/` — 免费 API 目录（public-apis/graphql-apis/freellmapi）

## 开发安全铁律
- **不直接改**：任何功能先在独立模块写好测试，通过后再接入本体
- **不断网**：改动不能导致 API 调用链中断或本体不可运行
- **不崩溃**：本体核心路径要保守、可回滚，不能改到只能靠电脑修复

## 当前活跃 Skill（14 个，核心优先级排序）

| 优先级 | Skill | 用途 |
|--------|-------|------|
| ★★★ | `loop-engineering` | 迭代循环引擎 BUILD→VERIFY→EVALUATE + 8 hook 点 + 3 注册方式 |
| ★★★ | `review-bot` | 代码/API/测试审查 |
| ★★★ | `cycle-agent` | 调试/修复/优化循环 |
| ★★☆ | `xlsx` | 表格/Excel |
| ★★☆ | `pptx` | PPT/幻灯片 |
| ★★☆ | `docx` / `doc-coauthoring` | Word 文档/报告写作 |
| ★★☆ | `pdf` | PDF 操作 |
| ★★☆ | `frontend-design` | 网页/UI 设计 |
| ★★☆ | `web-artifacts-builder` | Web 构件生成 |
| ★★☆ | `internal-comms` | 内部沟通/通知 |
| ★★☆ | `prompt-recommend` | 生图/提示词推荐 |
| ★★☆ | `free-api-directory` | 免费 API 查询 |
| ★☆☆ | `anthropic-skill-creator` | 创建/更新 skill |
| ★☆☆ | `gauntlet-loop-prompt` | Gauntlet 提示词生成 |

## Skill 触发偏好
- 优先按自然语言意图自动匹配并调用合适 skill，不要求用户输入显式命令
- 常见映射：表格/Excel → `xlsx`；PPT → `pptx`；Word/文档/报告 → `docx`/`doc-coauthoring`；PDF → `pdf`；网页/UI → `frontend-design`/`web-artifacts-builder`；审查/QA → `review-bot`；调试/优化 → `cycle-agent`/`loop-engineering`；内部沟通 → `internal-comms`；生图/提示词 → `prompt-recommend`

## 常用工具快捷方式
- `python3 /var/minis/skills/loop-engineering/scripts/loop_runner.py run <acceptance.md>` — 运行迭代循环
- `python3 /var/minis/shared/knowledge-base/kb.py <关键词>` — 知识检索
