# Omni-Agent 架构设计 v2

> 综合 Claude Code / GSD / Lattice / Ring / Codex 参考实现
> 2026-06-19

---

## 1. 架构总览

```
┌──────────────────────────────────────────────────────────────┐
│                       用户入口                                 │
│  CLI (omni) / Shell / MCP / 自然语言                           │
└──────────┬───────────────────────────────────┬────────────────┘
           │                                   │
           ▼                                   ▼
┌──────────────────────┐         ┌──────────────────────────┐
│    Orchestrator       │         │     MCP 协议层             │
│  主 Agent / Router    │◄──────►│  27 工具 / stdio+SSE      │
│  意图识别 / 路由       │         │  tools/call/list          │
└──────┬───────┬───────┘         └──────────────────────────┘
       │       │
       ▼       ▼
┌──────────┐ ┌──────────────────────────────────────────────┐
│ Commands │ │              Agent 工厂                        │
│ 22 CLI   │ │  ┌──────────┐ ┌──────────┐ ┌──────────────┐ │
│          │ │  │ GSD Agents│ │ 技能 Agent│ │ 自定义 Agent │ │
│          │ │  │ (34个)   │ │ (N个)    │ │ (用户创建)   │ │
└──────────┘ │  └──────────┘ └──────────┘ └──────────────┘ │
             └──────────────────┬───────────────────────────┘
                                │
                                ▼
       ┌──────────────────────────────────────────────────┐
       │                  Skill 系统                        │
       │  SKILL.md + frontmatter + triggers + hooks       │
       └──────────────────┬───────────────────────────────┘
                          │
                          ▼
       ┌──────────────────────────────────────────────────┐
       │                  Hook 系统                         │
       │  SessionStart / PreToolUse / PostToolUse / Stop  │
       │  UserPromptSubmit / Notification                  │
       │  rules/*.md 规则引擎                               │
       └──────────────────────────────────────────────────┘
```

---

## 2. 分层设计 (4 层)

### Layer 0: Orchestrator (编排层)

```
职责: 输入理解 → 意图路由 → Agent 调度 → 结果聚合
```

参考: Claude Code 主 Agent + GSD 的 phase 循环

```
输入 → 路由(route/run) → 调度(scaffold) → 执行(exec) → 验证(verify) → 沉淀(knowledge)
                                         ↓
                                  子 Agent 并行
```

**当前实现: `omni.py` dispatch + route/run/scaffold/exec**

**差距:**
- 无标准化 Agent 调度协议
- 无并行执行能力
- 无结果聚合层

### Layer 1: Agent 工厂

```
agents/
├── <agent-name>/
│   ├── SKILL.md           # Agent 定义 (role/focus/rubrics)
│   ├── commands/           # Agent 专用命令
│   └── references/         # 参考文档
```

每个 Agent = YAML frontmatter + Markdown body:

```yaml
---
name: code-reviewer
description: 并行审查代码质量
role: 资深代码审查工程师
focus: 架构/逻辑/安全/测试/性能
rubrics:
  - 每个问题必须给证据
  - 按 P0/P1/P2/P3 分级
output_format: REVIEW.md
triggers:
  - "审查代码"
  - "review code"
tools: [Read, Write, Bash, Grep, Glob]
models: [deepseek-v4-flash]
---
```

**GSD 34 个 Agent 参考:**

| 分类 | Agent 数 | 用途 |
|---|---|---|
| 研究/调研 | 8 | project-researcher, domain-researcher, phase-researcher, ai-researcher, advisor-researcher, framework-selector, research-synthesizer, user-profiler |
| 规划/设计 | 4 | planner, roadmapper, plan-checker, assumptions-analyzer |
| 编码/执行 | 3 | executor, code-fixer, codebase-mapper |
| 审查/审计 | 7 | code-reviewer, security-auditor, ui-auditor, ui-checker, eval-auditor, nyquist-auditor, integration-checker |
| 验证 | 2 | verifier, eval-planner |
| 调试 | 2 | debugger, debug-session-manager |
| 文档 | 4 | doc-writer, doc-synthesizer, doc-classifier, doc-verifier |
| 知识/沉淀 | 3 | mempalace-curator, intel-updater, pattern-mapper |

### Layer 2: Skill 系统

```
skills/<skill-name>/
├── SKILL.md              # 技能定义 (必选)
├── commands/             # 斜杠命令 (可选)
├── agents/               # 子 Agent 定义 (可选)
├── hooks/                # 事件处理器 (可选)
│   └── hooks.json
├── matchers/             # 规则匹配器 (可选)
├── templates/            # 模板文件 (可选)
└── references/           # 参考文档 (可选)
```

**SKILL.md 标准格式 (来自 Claude Code + GSD):**

```markdown
---
name: unique-skill-name
description: 清晰描述技能用途
version: 1.0.0
author: 
requires:
  env: [API_KEY_NAME]
  tools: [python3, curl]
  models: [model-name]
  hooks: [PreToolUse, PostToolUse]
triggers:
  - "触发词1"
  - "触发词2"
---

# Skill Name

## 概述
一句话说明

## 使用场景
- 场景1
- 场景2

## 工作流
1. 步骤1
2. 步骤2

## 输出格式
...
```

### Layer 3: Hook 系统 (已完成 5/6 事件)

当前: SessionStart / PreToolUse / PostToolUse / UserPromptSubmit / Stop
缺口: Notification (平台限制，暂不补)

---

## 3. 命令系统标准化

参考 Claude Code `.claude/commands/*.md` YAML frontmatter:

```markdown
---
description: 命令用途描述
allowed-tools: [Bash(git:*), Read, Write]
argument-hint: 可选参数提示
---

# 命令名称

## 上下文
- 当前状态: !`command`
- 相关数据: ...

## 任务

执行步骤...
```

**当前状态: `dev.py` 中 21 个命令函数，未标准化**
**目标: 支持 commands/*.md + Python handler 双模式**

---

## 4. 三级权限模型

参考 `settings-strict.json`:

```json
{
  "permissions": {
    "allow": ["Read", "Write", "Bash(git:*)"],
    "ask": ["Bash(rm:*)"],
    "deny": ["Bash(rm -rf /)", "WebSearch"]
  },
  "sandbox": {
    "autoAllowBashIfSandboxed": false,
    "excludedCommands": ["rm -rf"],
    "network": {
      "allowUnixSockets": [],
      "allowLoopback": true
    }
  }
}
```

**实现方式:**
- `config.permissions.json` 存储权限配置
- PreToolUse 钩子检查权限
- allow → 自动执行
- ask → 询问用户
- deny → 阻止并提示

---

## 5. GSD 阶段循环 (5 步 + 8 阶段映射)

```
GSD 5 步:  Discuss → Plan → Execute → Verify → Ship
Cycle 8 阶段: 诊断 → 设计 → 编码 → 审核 → 验证 → 调试 → 优化 → 知识库

映射关系:
  Phase 1 诊断     = GSD Discuss
  Phase 2 设计     = GSD Plan
  Phase 3 编码     = GSD Execute
  Phase 4 审核     = GSD Verify (code review)
  Phase 5 验证     = GSD Verify (testing)
  Phase 6 调试     = GSD Plan → Execute (循环)
  Phase 7 优化     = GSD Execute (refactor)
  Phase 8 知识库   = GSD Ship
```

---

## 6. 当前实现 vs 目标差距

| 模块 | 当前状态 | 目标 | 优先级 |
|---|---|---|---|
| Orchestrator | dispatch + route/run | 标准化 Agent 调度 | P1 |
| Agent 工厂 | 0 | agents/ 目录 + 创建命令 | P0 |
| Skill 系统 | SKILL.md (非标准) | 标准 frontmatter + triggers | P0 |
| 命令系统 | Python 函数 | commands/*.md + handler | P1 |
| 权限模型 | 0 | allow/ask/deny 三级 | P1 |
| 多 Agent 并行 | 0 | 并行审查/执行 | P2 |
| GSD Agent 资产 | 34 文件 (未引用) | 可实例化调用 | P1 |
| Hook 系统 | 5 事件 | 6 事件 (缺 Notification) | P3 |

---

## 7. 执行计划

### Phase 1: Agent 工厂 + Skill 标准化 (现在开始)

```
1. 创建 agents/ 目录 + agent 模板
2. 将 GSD 34 个 agent 注册到 agents/
3. 标准化 SKILL.md 格式
4. omni dev agent-create 命令
```

### Phase 2: 命令系统标准化

```
1. 创建 commands/ 目录
2. 支持 *.md + Python handler 双模式
3. omni dev command-create 命令
```

### Phase 3: 权限模型

```
1. config.permissions.json
2. PreToolUse 钩子集成
3. allow/ask/deny 界面
```

### Phase 4: 多 Agent 并行

```
1. 并行审查 pipeline
2. 结果聚合器
3. 置信度评分
```
