# Omni-Agent 新一代架构设计

> 综合 Claude Code / GSD / Codex + 行业最佳开源参考
> 2026-06-19 | 基于 learn-claude-code(67.5k⭐) / CowAgent(45.4k⭐) / nanobot(44.5k⭐) / OpenHands / DeepSeek-Reasonix

---

## 1. 行业现状总览

| 项目 | ⭐ | 核心架构 | 特色 |
|---|---|---|---|
| **learn-claude-code** | 67.5k | 20 课 Harness 工程 | Agent Loop → 工具 → 权限 → Hook → 子Agent → Skill → 上下文压缩 → 记忆 → 任务系统 → 团队 → MCP |
| **CowAgent** | 45.4k | Channel → Agent Core → Model | 3 层记忆 + Deep Dream + 自进化 + 技能市场 + 11 渠道 |
| **nanobot** | 44.5k | 超轻量 Agent | `/goal` 持久目标 + 多 Provider + MCP + WebUI |
| **OpenHands** | 开源 | Agent Canvas 控制台 | ACP 协议 + 多后端 + 自动化工作流 |
| **DeepSeek-Reasonix** | 23.2k | CLI 编码 Agent | DeepSeek 原生 + 终端编码 |
| **hermes-agent** | 197k | Agent 即服务 | 多模态 + 可成长的 Agent |

**核心结论**: 不再需要自己造基础轮子。这 6 个项目已经覆盖了 Agent 工程 90% 的基础建设。我们的优势在于 **深度整合 + 自循环引擎 + Android 原生能力**。

---

## 2. 参考架构详解

### 2.1 learn-claude-code — 20 课 Harness 工程

```
├── s01  Agent Loop          # 核心循环: LLM ↔ 工具 ↔ 环境
├── s02  Tool Use            # 原子工具: read/write/bash/glob/grep
├── s03  Permission          # 三级权限: allow/ask/deny
├── s04  Hooks               # 事件系统: SessionStart/PreToolUse/PostToolUse
├── s05  Todo Write           # 任务追踪
├── s06  Subagent            # 子Agent 隔离执行
├── s07  Skill Loading       # 按需加载 SKILL.md
├── s08  Context Compact     # 上下文压缩策略
├── s09  Memory              # 持久记忆层
├── s10  System Prompt       # 系统提示工程
├── s11  Error Recovery      # 容错机制
├── s12  Task System         # 任务依赖图
├── s13  Background Tasks    # 后台任务
├── s14  Cron Scheduler      # 定时调度
├── s15  Agent Teams         # 多 Agent 协作
├── s16  Team Protocols      # 团队通信协议(Async Mailbox)
├── s17  Autonomous Agents   # 自循环 Agent
├── s18  Worktree Isolation  # Git worktree 隔离
├── s19  MCP Plugin          # MCP 协议集成
└── s20  Comprehensive       # 综合 Agent
```

**核心哲学**: `Agent = Model (LLM) + Harness (环境)`

模型提供智能。Harness 提供环境。不试图用代码实现智能，只给模型最好的工具和环境。

### 2.2 CowAgent — 生产级 Agent Harness

```
Channel Layer: Web / WeChat / Telegram / Feishu / DingTalk / Slack / Discord / QQ
      ↓
Agent Core: Plan → Reason → Act → Loop
      ↓
  Tools: file I/O / terminal / browser / scheduler / MCP / web search / memory
  Skills: 技能市场 → 一键安装 / 对话创建 / GitHub
  Memory: 3 层 (Context → Daily → Core) + Deep Dream 蒸馏
Knowledge: 自动知识图谱 + Markdown Wiki + 可视化浏览
  ↓
Model Layer: Claude / GPT / Gemini / DeepSeek / Qwen / GLM / Kimi / MiniMax / 12+ 家
```

**核心特色**:
- Self-Evolution: 每晚自动回顾对话，改善技能、跟进未完成任务、巩固记忆
- Memory 3 层: 短期(Context) → 中期(Daily) → 长期(Core) 
- Deep Dream: 蒸馏碎片记忆为精炼长期条目
- Skill Hub: 开放技能市场

### 2.3 nanobot — 超轻量 Agent

**核心特色**:
- `/goal` 持久目标: 跨对话保持长期目标
- 极致轻量: 核心代码可读、可定制
- 内置 WebUI + MCP + 11 渠道
- 多 Provider + fallback_models 自动切换

### 2.4 OpenHands — 多 Agent 控制台

**核心特色**:
- ACP (Agent-Client Protocol): 标准化 Agent 通信协议
- 多后端: Docker / VM / 本地 / 云端
- 自动化工作流: Slack / GitHub / Linear 集成

---

## 3. Omni-Agent 新一代架构

基于以上 6 个参考项目的最佳实践，我们的新架构设计:

```
┌──────────────────────────────────────────────────────────────┐
│                      CHANNEL LAYER                           │
│  CLI (omni)  │  MCP Server  │  Web UI  │  Slack/Telegram     │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                    AGENT CORE                                 │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐    │
│  │          Agent Loop (s01, adapt from learn)           │    │
│  │  User → LLM → Tool → Result → Loop or Stop           │    │
│  │  Self-Evolution Loop (from CowAgent)                 │    │
│  │  Auto-Run-Loop (already built: loop_engine.py)       │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌───────────┐ ┌──────────┐ ┌─────────┐ ┌──────────────┐   │
│  │ Planning  │ │  Task    │ │ Context │ │ Error        │   │
│  │ (s12)     │ │  System  │ │ Compact │ │ Recovery     │   │
│  │           │ │  (s12)   │ │ (s08)   │ │ (s11)        │   │
│  └───────────┘ └──────────┘ └─────────┘ └──────────────┘   │
│                                                              │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                    SKILL & TOOL LAYER                         │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Tools (s02)                                          │    │
│  │  Bash   Read   Write   Edit   Glob   Grep   Search   │    │
│  │  Browser   Network   Docker   Git   Database         │    │
│  │  Android-native (Shizuku / A11y / Location)          │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────┐ ┌──────────────────────────┐       │
│  │  Skills (s07)        │ │  MCP Protocol (s19)      │       │
│  │  SKILL.md format     │ │  300+ MCP servers        │       │
│  │  Skill Hub / Market  │ │  stdio / SSE transports  │       │
│  │  34 GSD Agents       │ │  Hot reload              │       │
│  └─────────────────────┘ └──────────────────────────┘       │
│                                                              │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                  MEMORY & KNOWLEDGE                           │
│                                                              │
│  ┌─────────────────────┐ ┌────────────────────────────┐      │
│  │  Memory 3-tier      │ │  Knowledge Base            │      │
│  │  (from CowAgent)    │ │  (already built)           │      │
│  │  Context → Daily → │ │  /shared/knowledge-base/   │      │
│  │  Core (GLOBAL.md)   │ │  manhua/programming/design │      │
│  │  Deep Dream (夜间)  │ │  prompts/trending         │      │
│  └─────────────────────┘ └────────────────────────────┘      │
│                                                              │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                  INFRASTRUCTURE                               │
│                                                              │
│  ┌──────────┐ ┌─────────┐ ┌──────────┐ ┌────────────────┐  │
│  │Permission│ │  Hooks  │ │Worktree  │ │ Background     │  │
│  │(s03)     │ │  (s04)  │ │Isolation │ │ Tasks (s13)    │  │
│  │allow/ask │ │ Pre/Post│ │ (s18)    │ │ Cron (s14)     │  │
│  │/deny     │ │ ToolUse  │ │          │ │                │  │
│  └──────────┘ └─────────┘ └──────────┘ └────────────────┘  │
│                                                              │
│  ┌──────────┐ ┌─────────┐ ┌──────────────────────────┐     │
│  │Subagent  │ │  Team   │ │  Agent-Client Protocol   │     │
│  │(s06)     │ │(s15-16) │ │  (ACP, from OpenHands)   │     │
│  │隔离执行   │ │ 团队协作│ │  标准化通信协议           │     │
│  └──────────┘ └─────────┘ └──────────────────────────┘     │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

---

## 4. 逐层设计

### 4.1 Agent Loop (核心循环)

参考 learn-claude-code s01 和 nanobot 的 `/goal`:

```python
def agent_loop(messages, goal=None):
    """统一 Agent 循环"""
    while True:
        # 附加持久目标
        if goal:
            inject_goal(messages, goal)
        
        # LLM 推理
        response = llm.chat(messages, tools=ALL_TOOLS)
        messages.append(response)
        
        if response.stop_reason != "tool_use":
            return response.text
        
        # 执行工具
        for block in response.tool_blocks:
            result = execute_tool(block.name, block.args)
            messages.append({"role": "tool", "content": result})
```

**创新**: 自循环引擎 (已实现) 在此基础上增加 `audit → fix → re-audit` 的内循环。

### 4.2 权限模型 (s03)

```json
{
  "permissions": {
    "allow": ["Read", "Write", "Bash(git:*, python3 *, ruff *)", "Glob", "Grep"],
    "ask": ["Bash(rm:*, chmod *, docker *)", "Write(system/**)"],
    "deny": ["Bash(rm -rf /)", "Bash(dd *)", "WebSearch(unsafe*)"]
  }
}
```

### 4.3 Hook 系统 (s04)

```
事件链 (已实现 5/6):
  SessionStart → UserPromptSubmit → PreToolUse → PostToolUse → Stop
  缺: Notification (平台限制)

Hook 注册:
  dev hook add --event PreToolUse --action "检查权限"
  dev hook add --event PostToolUse --action "记录工具使用"
```

### 4.4 Skill 系统 (s07 + CowAgent)

```yaml
# SKILL.md 标准格式
---
name: code-reviewer
description: 并行审查代码质量
version: 1.0.0
requires:
  env: []
  tools: [ruff, mypy, bandit]
triggers:
  - "审查代码"
  - "review code"
  - "代码审计"
---

# Skill: Code Reviewer

## 工作流
1. 运行 ruff 检查 → fix
2. 运行 mypy 检查 → 标记
3. 运行 bandit 检查 → 标记
4. 汇总报告 REVIEW.md
```

**特色**:
- Skill Hub: 共享技能市场 (参考 CowAgent)
- 一键安装: `omni skill install <name>`
- 对话创建: `skill-creator` 通过对话生成技能

### 4.5 Memory 3 层 (CowAgent + 我们已有的)

| 层级 | 存储 | 保留 | 机制 |
|---|---|---|---|
| Context | 对话历史 | 当前会话 | 自动裁剪 |
| Daily | `daily/YYYY-MM-DD.md` | 30 天 | 自动写入 |
| Core | `GLOBAL.md` | 永久 | 用户确认 |

**Deep Dream**: 夜间自动蒸馏 Daily 记忆到 Core (参考 CowAgent)

### 4.6 MCP 协议 (s19)

```json
{
  "mcp_servers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/var/minis"]
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"]
    },
    "sequential-thinking": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]
    }
  }
}
```

**300+ 可用 MCP 服务器**: filesystem / github / gitlab / postgres / sqlite / redis / puppeteer / playwright / brave-search / sequential-thinking / memory / fetch / ...

### 4.7 子Agent + 团队 (s06, s15-16)

参考 learn-claude-code 的邮件异步通信:

```python
# 团队协作
class AgentMailbox:
    """异步邮箱: Agent 间通信"""
    async def send(self, to: str, message: dict): pass
    async def receive(self, mailbox: str) -> list: pass

# 子Agent 隔离
class Subagent:
    """隔离执行环境"""
    def __init__(self, skills: list, tools: list, permissions: list):
        self.sandbox = WorktreeIsolation()
        self.context = Context()
```

### 4.8 自循环引擎 (已实现 + 增强)

当前 `loop_engine.py` 已有:
- 多维审计: ruff / unittest / bandit / mypy / duplicate
- 自动修复: ruff --fix
- LLM 修复: 测试失败自动诊断
- 缰绳: max_loops / timeout / stalled detection

**增强方向** (从参考项目吸收):
- 增量审计 (只扫描改动文件)
- 性能审计 (基准测试退化检测)
- 架构审计 (依赖图 / 模块耦合)
- 安全审计深化 (SAST / SCA)

---

## 5. 与参考项目的差距分析

| 能力 | 我们有 | 差距 | 来源参考 |
|---|---|---|---|
| Agent Loop | ✅ loop_engine.py | 需统一所有入口 | s01 |
| Tool System | ✅ bash/read/write | 缺 glob/grep/search 标准化 | s02 |
| Permission | ❌ | 缺三级权限 | s03 |
| Hooks | ✅ 5 事件 | 缺 Notification | s04 |
| Todo/Plan | ❌ | 缺任务追踪系统 | s05, s12 |
| Subagent | ❌ | 缺隔离执行 | s06 |
| Skill System | ✅ 有但非标准 | 缺 frontmatter + triggers | s07 |
| Context Compact | ❌ | 缺自动压缩 | s08 |
| Memory 3-tier | ✅ Context + Daily | 缺 Deep Dream 蒸馏 | s09, CowAgent |
| System Prompt | ✅ | 缺动态组装 | s10 |
| Error Recovery | ❌ | 缺自动恢复 | s11 |
| Task System | ❌ | 缺依赖图 | s12 |
| Background Tasks | ❌ | 缺后台执行 | s13 |
| Cron | ❌ | 缺定时任务 | s14 |
| Agent Teams | ❌ | 缺团队协作 | s15-16 |
| Autonomous | ✅ run-loop | 可更深度 | s17 |
| Worktree | ❌ | 缺隔离 | s18 |
| MCP | ❌ | 缺 300+ 生态 | s19 |
| Knowledge Base | ✅ | 已建好 | CowAgent |
| Self-Evolution | ❌ | 缺自动成长 | CowAgent |
| Channels | ❌ | 缺多渠道 | CowAgent, nanobot |
| ACP | ❌ | 缺标准化协议 | OpenHands |
| WebUI | ❌ | 缺可视化 | nanobot, CowAgent |

---

## 6. 执行路线图

### Phase 1 (P0): 补齐核心基础设施

```
Week 1-2:
  □ Permission 三级: allow/ask/deny (s03)
  □ Task System: 任务依赖图 + 追踪 (s05, s12)
  □ Skill 标准化: frontmatter + triggers (s07)
  □ Context Compact: 自动压缩 (s08)

Week 3-4:
  □ Subagent: 隔离执行环境 (s06)
  □ Error Recovery: 自动容错 (s11)
  □ MCP 协议集成: 基础 filesystem/github (s19)
  □ Self-Evolution: 夜间记忆蒸馏 (CowAgent)
```

### Phase 2 (P1): Agent 协作与生态

```
  □ Agent Teams: 异步邮箱通信 (s15-16)
  □ Worktree Isolation: Git worktree 隔离 (s18)
  □ Background Tasks + Cron (s13-14)
  □ Channel: Web UI (参考 nanobot)
  □ Skill Hub: 市场 + 一键安装 (CowAgent)
```

### Phase 3 (P2): 生产化

```
  □ ACP 协议: 标准化 Agent 通信 (OpenHands)
  □ WebUI: 可视化控制台
  □ Telemetry: 使用数据 + 轨迹收集
  □ Security Hardening: 沙箱强化
```

---

## 7. 推荐直接引入的开源组件

| 组件 | 来源 | 用途 |
|---|---|---|
| MCP servers | 社区 | 300+ FS/GitHub/DB/Browser 工具 |
| @anthropic/sdk | Anthropic | 标准 API 客户端 |
| @openhands/agent-canvas | OpenHands | 前端控制台 |
| Skill Hub API | CowAgent | 技能市场 |

**不要造轮子**: 工具标准化 (glob/grep)、MCP 协议、多 Provider 路由、WebUI 前端 — 这些都有现成的开源实现。
