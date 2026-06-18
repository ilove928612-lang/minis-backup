# CHANGELOG

> 自动生成于 2026-06-18 18:57

## 🚀 新功能
- 新增 shell 交互式命令模式
- 新增开发工具链文档 dev-toolchain.md
- 新增 dev 命令: 项目级开发工具链
- 新增 tool 命令: Android 系统工具链统一入口
- gen-image --describe: 图片反描述生成优化 prompt
- gen-image --compare 多风格对比 + generate --auto 自动出图
- gen-image --image 参考图生图 (图生图/变体)
- gen-image --process: 本地 Pillow 图片处理 (零 API 成本)
- 三个体验修复: generate 传model/exec提示出图/gen-video --project
- gen-video 增强: --from-file / --enhance / --aspect
- gen-image --aspect 快捷宽高比 + 全局 omni 命令
- gen-image --from-file: 从文件批量生图
- MCP 扩增至 27 工具: 新增设计/三维/代码/调色板
- 新增 MCP 服务器: 12 个工具通过 stdio/HTTP 暴露给任意 MCP 客户端
- 新增 Computer Use (cu) 命令: Android 设备操控
- gen-image 新增 --seed/--steps/--cfg-scale + inspect HTML 报告
- gen-video API 实际集成: 修复异步任务轮询 + 帧数 8n+1 限制
- 新增 exsearch 命令: 搜索 51 个外部 prompt 文件
- 为 12 个命令添加 --help 文档
- projects 表新增 video 列检测 .mp4 产物
- generate 支持 --model 切换视频/图片 + gen-video --frames/--fps/--size
- gen-image --quality 画质控制
- gen-video 异步任务轮询 + gen-image/gen-video --model
- gen-image 支持 --negative 反提示词 + --save 快捷保存 + gen-video --dry-run
- gen-image --dry-run 查看最终 prompt 不调 API
- gen-image --project 无 prompt 时列出可用 prompts
- gen-image 支持 --select N 读取项目 prompt 出图
- 新增 gen-video 短视频生成命令
- gen-image prompt 增强系统升级: 支持 --enhance 英文扩写
- 修复 minis:// URL 百分号编码 + gen-image --list-styles

## 🐛 修复
- toolchain: dev commit/review/precommit + .gitignore + fix import os
- 修 projects 默认表格输出丢失 + shell 体验优化
- 审计修复: 自然语言参数拆分 + 快速匹配 bug
- code_project 修复: 语言名→扩展名映射 + 27 MCP 工具最终版
- 审计修复: exec 死代码清理 + ROADMAP v0.3 过时标记
- Computer Use 代码审查修复: 边界守卫+失败防护+冗余清理+健壮解析

## 🔧 重构
- README 全面重写: 19 个命令/27 MCP 工具/6 域完整文档
- 清理 4 个废弃函数: 减少代码 7KB
- generate from brief 优化: 一次 LLM 调用替代 N+1 次
- gen_image 3 次自动重试 + gen_video 指数退避轮询 + 产物清理

## 📖 文档
- exec 自动生成输入 + research/documentation 零配置使用
- documentation 域 LLM 驱动升级: 真实文档草稿

## 🛠️ 工具链
- mcp call/list: 直接调用 MCP 工具不需客户端
- 补 P0 工具链: pyproject.toml + ruff + bandit
- projects 增强: --json (MCP) / --stats (聚合统计)
- MCP 工具扩增: 从 14 增至 22 个工具
- MCP v2 升级: 14 工具 + 3 资源 + 3 prompt + SSE 传输

## 📌 其他
- exec creative/film 改为一次 LLM 调用生成高质量 prompts
- 自然语言入口: 直接说话不用记命令
- creative/film scaffold 模板升级: 自带填写说明
- research 域 LLM 驱动升级: 真实对比矩阵+研究报告
- generate 支持 --dry-run + film 项目视频生成
- generate from brief 自动 LLM 增强 prompt + 保存到项目
- creative/film 项目 exec 自动增强 prompts
- Omni-Agent 全功能集成: 6 大能力域完整工作流
- Initial backup: Minis project source code

---
合计 61 次提交

