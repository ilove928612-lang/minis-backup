# Claude Code 完整架构深度拆解 & 2026 年前沿 Agent 架构对比

> 参考: CC 官方文档 / learn-claude-code s01-s20 / CowAgent / nanobot / OpenHands / hermes-agent / DeepSeek-Reasonix
> 2026-06-19

---

## TL;DR — 调研够不够全？

**不够。之前的调研漏了 3 件大事**：

1. **CC 不只工具链** — 工具链只是 25 个工具中的一部分。CC 的完整结构是 **5 大模块 + 1 个核心循环**：Agent Loop、工具系统、权限系统、Hook 系统、任务系统、记忆系统、团队系统、MCP 系统、隔离系统、技能系统
2. **2026 年最热的不是 "框架"** — 是 **MCP 协议** (300+ 服务器生态) + **ACP 协议** (Agent 间通信标准) + **Harness 工程化** (learn-claude-code 证明 Agent = Model + Harness 已经成共识了)
3. **CowAgent 的 Self-Evolution (自进化)** — 这不是花哨功能，是**最被低估的生产力倍增器**。每晚自动复盘对话，改进技能、跟进来完成任务、沉淀知识

---

## 1. Claude Code 的 5 大模块 + 1 个核心

### 核心 — Agent Loop (不变)

```
while True:
    response = llm.chat(messages, tools=ALL_TOOLS)
    if stop_reason != "tool_use": break
    for block in response.content:
        → 5 步验证管线 → 执行 → 结果追加回 messages
```

这个循环从 s01 到 s20 从没变过。所有模块**挂在循环上，不写进循环里**。

### 模块 1: 工具系统 (25 个工具, 9 大类)

之前已经详细分析过。核心设计：**加一个工具 = 加一行**。

### 模块 2: 权限系统 (s03) — 执行前做判断

**三道闸门**：

```
闸门 1: 硬拒绝列表       rm -rf /, sudo, shutdown → 直接阻止
闸门 2: 规则匹配         写工作区外、rm 文件 → 需审批
闸门 3: 用户审批         用户决定 allow/deny
```

权限规则支持 pattern：

```json
"allow": ["Bash(npm run *)", "Read(~/secrets/**)"],
"ask": ["Edit(/src/**)", "Bash(rm *)"],
"deny": ["Bash(rm -rf /)"]
```

**不简单**: 不是全局 allow/deny，是**每工具 + 每参数 pattern** 的细粒度控制。

### 模块 3: Hook 系统 (s04) — 挂在外面的扩展点

4 个事件，覆盖 Agent 完整生命周期：

| 事件 | 时机 | 做什么 |
|---|---|---|
| **UserPromptSubmit** | 用户输入后，LLM 前 | 输入验证、注入上下文 |
| **PreToolUse** | 工具执行前 | 权限检查、日志、拦截 |
| **PostToolUse** | 工具执行后 | 自动 git add、大输出告警 |
| **Stop** | 循环退出时 | 清理、统计、强制续跑 |

关键设计：**扩展不侵入循环**。循环只调 `trigger_hooks("PreToolUse", block)`。加新功能 = 注册新 hook，不修改循环本身。

### 模块 4: 记忆系统 (s09 + CowAgent 三层架构)

CC 官方现在有 auto memory（自动记忆），但参考 CowAgent 的 3 层更完整：

```
Context (当前对话) → Daily (天级记忆) → Core (永久记忆 GLOBAL.md)
    自动裁剪             梦境蒸馏蒸馏            用户确认
```

**Deep Dream 梦境蒸馏** (CowAgent 独有，CC 没有)：
- 每晚自动跑
- 把 Daily 中的碎片记忆蒸馏成精炼的 Core 条目
- 生成叙事性日记（今天做了什么、改了什么）

### 模块 5: 团队系统 (s15-16) — 异步邮箱通信

```
Lead Agent                    Teammate 1
  │                            │
  ├─ spawn_teammate ───────►   │  (独立线程)
  │                            │
  │   send_message            │
  ├─────────────────────────► │
  │   (文件收件箱 .jsonl)      │
  │◄──────────────────────────│
  │   inbox 注入到下一轮       │
  │                            │
  └─ 任务板 (task graph) ──►  │  (任务认领)
```

子 Agent vs 队友：

| | 子 Agent (s06) | 队友 (s15) |
|---|---|---|
| 生命周期 | 一次性 | 持久 (idle loop) |
| 通信 | 只回传结论 | 异步收件箱 |
| 上下文 | 完全隔离 | 通过消息共享 |
| 工具 | 继承/指定 | 简化工具集 |

### 模块 6: 任务系统 (s12) — 依赖图

```
task_001: "修复认证模块"   → depends: task_003
task_002: "重写数据库层"   → depends: task_003
task_003: "安装 PostgreSQL" → no deps
```

每个任务是一个 JSON 文件，有 status/depends/assigned_to/worktree 字段。

### 模块 7: 隔离系统 (s18) — Git Worktree

```
主分支 → git worktree add .claude/worktrees/task_001
         → 独立目录、独立分支
         → 多个 task 并行互不干扰
```

### 模块 8: MCP 系统 (s19) — 外部能力接入

```
connect_mcp("filesystem")
  → 下一轮工具池里出现 mcp__filesystem__read
  → 300+ MCP servers 可用
```

### 模块 9: 技能系统 (s07)

```yaml
# SKILL.md
---
name: deploy
description: Deployment workflow
allowed-tools: [Bash(npm run *), Write]
---
```

### 模块 10: 其他关键机制

| 机制 | 在哪 | 做什么 |
|---|---|---|
| Context Compact (s08) | LLM 前压缩管线 | 先压大输出 → 再裁历史 → 再压 tool_result |
| Error Recovery (s11) | LLM 调用包裹 | 429/529 重试 → max_tokens 升级 → fallback 模型 |
| Background Tasks (s13) | bash 慢操作 | daemon thread 异步执行，主循环不阻塞 |
| Cron (s14) | 独立 daemon 线程 | 每秒检查，命中注入 `[Scheduled]` |
| Workflow 工具 | s20 | 编排 N 个子 Agent，返回合并结果 |
| PlanMode | 内置工具 | 先设计再编码 |

---

## 2. 2026 年最新热门 Agent 架构全景

### 排行榜 (按⭐排序)

| 项目 | ⭐ | 核心定位 | 语言 | 最近更新 |
|---|---|---|---|---|
| **learn-claude-code** | 67.5k | Harness 工程教学 | Python | 6月 |
| **CowAgent** | 45.4k | 生产级 Agent Harness | Python | 6月19日 |
| **nanobot** | 44.5k | 超轻量个人 Agent | Python | 6月19日 |
| **OpenHands** | 社区 | Agent 控制台 + ACP | TypeScript | 6月 |
| **hermes-agent** | 197k | 可成长 Agent | Python | 6月19日 |
| **DeepSeek-Reasonix** | 23.2k | 编码 Agent | Go | 6月 |

### 各架构对比

| 维度 | **Claude Code** | **CowAgent** | **nanobot** | **learn-claude-code** | **OpenHands** |
|---|---|---|---|---|---|
| **核心循环** | Agent Loop | Plan → Act → Loop | Agent Loop | Agent Loop | 多后端调度 |
| **工具数** | 25 | 10+ | 10+ | 20+ (教学) | 可配置 |
| **权限** | ✅ 3 级 + pattern | ❌ 简化 | ✅ 白名单 | ✅ 3 级教学 | ❌ 外部 |
| **Hook** | ✅ 4 事件 | ❌ 无 | ✅ 生命周期 | ✅ 4 事件 | ❌ |
| **记忆** | ✅ auto memory | **✅ 3 层 + Deep Dream** | ✅ Dream | ✅ 教学级 | ❌ |
| **自进化** | ❌(计划) | **✅ 核心特色** | ❌ | ❌ | ❌ |
| **团队** | ✅ Agent Teams | ❌ | ❌ | ✅ 教学级 | ✅ ACP |
| **MCP** | ✅ 原生 | ✅ 原生 | ✅ 原生 | ✅ 教学级 | ✅ 插件 |
| **渠道** | CLI/IDE/Web | **✅ 11 渠道** | ✅ 11 渠道 | CLI | Web 控制台 |
| **Task 系统** | ✅ 6 工具 | ✅ scheduler | ✅ /goal | ✅ 教学级 | ✅ 自动化 |
| **隔离** | ✅ Worktree | ❌ | ❌ | ✅ 教学级 | ✅ Docker |
| **部署** | npm/native | **✅ 一键脚本** | **✅ pip 安装** | git clone | Docker/VM |
| **WebUI** | ❌ (有 Web 版) | **✅ 完整控制台** | ✅ WebUI | ✅ 教学 Web | **✅ 完整控制台** |

### 核心发现

1. **learn-claude-code 是教学王者** — 20 课的课程体系覆盖了 CC 全部机制。每一课只加一个机制，从 0 到完整 Harness。这不是框架，这是**教材**

2. **CowAgent 是生产王者** — 唯一一个同时具备 3 层记忆 + Deep Dream + 自进化 + 11 渠道 + Skill Hub + MCP 的完整 Harness。而且它和我们的 Knowledge Base 理念完全一致

3. **nanobot 是最轻量的** — pip 安装即用，`/goal` 持久目标、内置 WebUI、多 Provider。43k⭐ 说明**轻量即正义**

4. **OpenHands ACP 是未来方向** — Agent-Client Protocol 标准化 Agent 间通信，CC 目前还是自定协议

5. **hermes-agent (197k⭐) 是最热的** — "The agent that grows with you"，但看架构描述更像是推理类 Agent，不是编码 Agent

---

## 3. 各架构的独特优势

### Claude Code 的不可替代优势

1. **工具链完整性** — 25 个工具覆盖全部场景，其他项目通常 10-15 个
2. **权限细粒度** — 支持 `Bash(npm run *)` 这种 pattern
3. **Hook 系统** — 所有扩展挂在事件上，不侵入循环
4. **Worktree 隔离** — Git worktree 级别的沙箱，多 task 互不干扰
5. **商用成熟度** — 官方维护、文档完备、故障排查体系

### CowAgent 的不可替代优势

1. **自进化 (Self-Evolution)** — 每晚自动复盘、改进技能、跟进任务、沉淀知识。这相当于你的 Agent 在**睡觉时也在学习**
2. **3 层记忆 + Deep Dream** — Context→Daily→Core 三层。Deep Dream 把碎片记忆蒸馏成精炼条目。我们的记忆只做了 Context + Daily，缺了蒸馏这一步
3. **Skill Hub** — 开放技能市场。不是"你可以写技能"，而是"安个按钮就能装技能"
4. **11 渠道** — 微信/飞书/钉钉/QQ/Telegram/Slack/Discord...一个 Agent 同时服务所有平台

### nanobot 的不可替代优势

1. **极致轻量** — pip install nanobot-ai 即用。核心代码可读
2. **`/goal` 持久目标** — 跨对话保持长期目标，和我们 run-loop 理念一致
3. **内置 WebUI** — 开箱即用，不需要另外搭前端

### OpenHands 的不可替代优势

1. **ACP 协议** — Agent-Client Protocol。标准化 Agent 通信，将来多 Agent 协作的基础
2. **多后端** — 本地 / Docker / VM / 云端随便切换
3. **前端控制台** — 可视化管理 Agent、自动化、渠道

---

## 4. CC 的真正优势在哪 — 重新评价

CC 比其他项目强的地方**不是单个功能**，而是**整个系统的设计一致性**：

1. **循环唯一** — 所有机制挂在循环上，不写进循环里。s20 综合 Agent 的循环和 s01 一样
2. **扩展点标准化** — TOOLS + TOOL_HANDLERS 加工具、register_hook 加扩展、permissions.json 加规则。所有扩展都是"加一行"
3. **模块不重叠** — 权限不写在工具里，安全不散落在各处。权限走 PreToolUse hook，安全走 deny list
4. **每个机制都做一件事** — 25 个工具、4 个 hook 事件、3 道权限门。不冗余

**其他项目有的功能 CC 确实没有**：
- **Deep Dream 记忆蒸馏** (CowAgent 独有) — CC 的 auto memory 没有蒸馏这一步
- **自进化** (CowAgent 独有) — CC 没有"每晚自我复盘"
- **11 渠道接入** (CowAgent) — CC 只有 CLI/IDE/Web
- **极致轻量部署** (nanobot) — CC 依赖 Node.js 18+

---

## 5. 对我们自己的定位

### 我们已经有的 (和 CC 对齐度)

| CC 模块 | 我们 | 对齐度 |
|---|---|---|
| Agent Loop | loop_engine.py | ⚠️ 还需要统一入口 |
| 工具系统 | 5 个 ✅ | ❌ 缺 Glob/Grep + 标准注册 |
| 权限系统 | ❌ | **P0** |
| Hook 系统 | 5 事件 ✅ | 缺 Notification |
| 记忆系统 | Daily + GLOBAL.md | ⚠️ 缺 Deep Dream |
| 知识库 | 已建好 ✅ | 和 CowAgent 对齐 |
| Skill 系统 | 有 SKILL.md | ❌ 缺 frontmatter |
| MCP | ❌ | **P0** |
| Task 系统 | ❌ | **P0** |
| 团队系统 | ❌ | 未来 |
| Context Compact | ❌ | P1 |
| Error Recovery | ❌ | P1 |

### 应该抄谁的

| 我们要的能力 | 参考谁 | 为什么 |
|---|---|---|
| **工具链架构** | learn-claude-code s02-s03 | CC 工具的完整教学版，代码即文档 |
| **权限系统** | learn-claude-code s03 | 三道闸门 + pattern，标准实现 |
| **Hook 系统** | learn-claude-code s04 | 4 事件完美覆盖，代码 100 行 |
| **记忆 3 层 + Deep Dream** | CowAgent | 我们已有 2 层，补 Deep Dream 就够了 |
| **自进化** | CowAgent | 每晚自动复盘，功能增量最小但效果最大 |
| **轻量部署** | nanobot pip install | 我们的目标用户是个人，不是团队 |
| **Skill Hub** | CowAgent | 开放技能市场，社区驱动 |
| **WebUI** | nanobot | 轻量内嵌，不需要全栈前端 |
| **ACP 协议** | OpenHands | 未来多 Agent 互联标准 |
