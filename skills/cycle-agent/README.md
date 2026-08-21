# Omni-Agent

> 手机上的全能智能体工作台 — 22 个命令 / 27 个 MCP 工具 / 6 大能力域

## 3 分钟快速上手

```bash
# 安装全局命令（一次）
omni status

# 直接说话
omni "画一只可爱的猫 --style ghibli"
omni "项目完成的怎么样"

# 完整项目链路
omni scaffold creative "海报设计"     # 创建项目
# 编辑 brief.md 填入用途/受众/尺寸/风格
omni exec .                           # 自动生成 3 方向 prompt
omni generate . --auto                # 自动出图
omni projects --stats                 # 查看总览

# 开发
omni dev check                        # 全面体检
omni dev hook status                  # 查看钩子
```

## 全部 22 个命令

| 分类 | 命令 | 用途 |
|---|---|---|
| 🎨 生图 | `gen-image` | 一键生图 (23 参数/14 风格/扩写/重试/对比/反描述) |
| | `gen-video` | 短视频 (异步轮询/帧对齐) |
| | `generate` | 项目内出图/视频 (--auto 一键) |
| 📋 项目 | `scaffold` | 6 域创建工作区 |
| | `exec` | 自动分析/出图/报告 |
| | `projects` | 总览/JSON/统计 |
| | `inspect` | 代码审查 (MD+HTML) |
| 🔍 检索 | `search` / `exsearch` | 双路搜索 / 51 个外部文件 |
| | `route` / `run` | 需求路由 / 执行计划 |
| | `domains` / `template` / `phase` | 能力域 / 模板 / 阶段 |
| 📱 设备 | `cu` | 手机控制 (9 子命令) |
| | `tool` | 系统工具 (12 个) |
| 🔧 开发 | `dev` | 开发工具链 (19 子命令) |
| | `mcp` | MCP 服务器 (27 工具) |
| | `shell` | 交互式 (Tab 补全/自然语言) |
| 🖥️ 系统 | `status` / `scan` / `dashboard` | 体检/扫描/仪表盘 |

## 项目总览 (dev stats)

```text
Git 提交: 63 次
代码量:   ~7000 行 Python / 10 个文件
测试:     17 个单元测试 ✅
外部:     Pillow / ruff / bandit / Agnes API / deepseek-v4-flash
能力域:   data / security / creative / film / research / documentation
```

## 文件结构

```
skills/cycle-agent/
├── omni.py              # 主 CLI (3561 行)
├── mcp_server.py        # MCP 服务器 (27 工具)
├── computer_use.py      # 设备控制
├── dev.py               # 开发工具链 (19 命令)
├── shell.py             # 交互式 Shell
├── tool.py              # 12 系统工具
├── healthcheck.py       # 体检
├── capability-scanner.py
├── kb_retrieve.py       # 知识检索
├── build-index.py       # 索引构建
├── hooks/               # 事件钩子系统
│   ├── hooks.json
│   ├── hooks.py         # 规则引擎
│   ├── handlers/        # 4 个事件处理器
│   └── rules/           # 安全规则文件
├── templates/
├── tests/
├── external/            # 51 个参考文件
└── README.md
```

## 工作流示例

```bash
# 一句话出图
omni "画一只柯基 --style ghibli"

# 交互模式
omni shell
➤ scaffolds → Tab 提示 data/security/creative/...
➤ 画一只猫 → 自动路由到 gen-image
➤ exit

# 代码审查 + 提交
omni dev review
omni dev commit

# MCP 直接调用
omni mcp call projects '{}'
omni mcp call gen_image '{"prompt":"cat","dry_run":true}'
```
