# 多 Agent 团队协作架构 — 6 个参考项目深度对比

> 从 2 个 Agent 到 5+ 个 Agent 的团队化分工
> 2026-06-19 | 基于真实源码

---

## 0. 关键结论

**你说得对。双 Agent 的参考价值极小。**

2026 年的行业前沿已经不是"两个 Agent 切换模式"，而是 **真正的多 Agent 团队协作**：
- Lead Agent 负责拆分任务、协调
- 多个 Teammate Agent 各司其职、异步通信
- 共享任务板、文件收件箱、生命周期管理

---

## 1. 各项目的多 Agent 能力

| 项目 | 多 Agent? | 架构 | 成熟度 |
|---|---|---|---|
| **learn-claude-code s15-s20** | ✅ | Lead + Teammates / 异步收件箱 / 状态机 / 自治生命周期 | ⭐⭐⭐⭐⭐ 最完整的教学实现 |
| **CC (Claude Code)** | ✅ | Agent Teams + SendMessage / Workflow 编排 / Subagent | ⭐⭐⭐⭐⭐ 生产验证 |
| **CowAgent** | ⚠️ 单 Agent | 多渠道路由，无原生多 Agent 团队 | ⭐⭐ |
| **OpenHuman** | ❌ 单 Agent | 主打记忆 + 集成，非多 Agent | ⭐ |
| **opencode** | ❌ 双 Agent | build/plan 切换，非团队协作 | ⭐ |
| **nanobot** | ❌ 单 Agent | 轻量，非多 Agent | ⭐ |
| **AutoGen (59k⭐)** | ✅ | 对话式多 Agent 编排 | ⭐⭐⭐⭐ |
| **CrewAI (54k⭐)** | ✅ | 角色扮演 + 任务委派 | ⭐⭐⭐⭐ |
| **LangGraph (35k⭐)** | ✅ | 图编排 + 状态机 | ⭐⭐⭐⭐ |
| **OpenHands ACP** | ✅ | 标准化 Agent-Client 协议 | ⭐⭐⭐ 协议标准 |

---

## 2. learn-claude-code 多 Agent 架构 (s15-s20) — 最完整的参考

### 核心拓扑

```
                    Lead Agent (主 Agent)
                     │
                     │  spawn_teammate
                     ├──────────────────────────┐
                     │                          │
                     ▼                          ▼
              Teammate A                   Teammate B
              (独立线程)                    (独立线程)
              tools: bash/read/write       tools: bash/read/write
                     send_message                send_message
                     list/claim/complete_task    list/claim/complete_task
                     │                          │
                     │  send_message (收件箱)    │
                     ├──────────────────────────┤
                     │         MessageBus        │
                     │    (文件 .jsonl 收件箱)    │
                     └──────────────────────────┘
                              │
                              ▼
                     Lead 每轮检查收件箱
                     → 注入 history
                     → LLM 看到队友消息
```

### 通信机制: MessageBus (文件收件箱)

```python
class MessageBus:
    def send(self, from_agent, to_agent, content, msg_type="message"):
        # 在对方的 .jsonl 文件追加一行
        inbox = MAILBOX_DIR / f"{to_agent}.jsonl"
        with open(inbox, "a") as f:
            f.write(json.dumps(msg) + "\n")

    def read_inbox(self, agent):
        # 消费式读取：读完即删
        inbox = MAILBOX_DIR / f"{agent}.jsonl"
        msgs = [json.loads(line) for line in inbox.read_text().splitlines()]
        inbox.unlink()
        return msgs
```

**为什么用文件不是内存队列？** CC 真实源码也用文件收件箱（`~/.claude/teams/{team}/inboxes/`），加 `proper-lockfile` 防并发写冲突。文件持久化的好处：跨进程可见、可审计、重启不丢。

### 协议层: 状态机 (s16)

```
Lead                          Teammate
  │                              │
  ├─ request_shutdown ────────► ├─ handle_shutdown_request
  │   {request_id: "r1"}        │   → 清理工作
  │                              │   → 回复 shutdown_response
  │◄──── shutdown_response ─────┤
  │   {request_id: "r1"}        │
  │                              │
  ├─ request_plan ────────────► ├─ 制定计划
  │   {task: "重构认证模块"}      │   → 回复 submit_plan
  │◄──── submit_plan ──────────┤
  │   {plan: "1. 分析...}       │
  │                              │
  ├─ review_plan ────────────► │
  │   {approve: true}           │
```

四个协议类型：`message / shutdown_request / shutdown_response / plan_request / plan_response`

核心设计：
- **request_id**: 每个请求唯一 ID，Lead 通过 `match_response()` 把响应和请求关联
- **dispatch_message**: 队友收到消息后按 type 路由到对应的 handler
- **pending_requests**: 追踪在途请求的状态

### 自治生命周期: WORK/IDLE/SHUTDOWN (s17)

```
    ┌─────────────────────────────────────┐
    │               WORK                   │
    │  收到 inbox → 处理 → 还有工具调用?    │
    │    是 → 继续 WORK                     │
    │    否 → IDLE                         │
    └────────────┬────────────────────────┘
                 │ 完成当前任务
                 ▼
    ┌─────────────────────────────────────┐
    │               IDLE                   │
    │  每 5s 轮询:                          │
    │    ├ inbox 有消息? → WORK             │
    │    ├ 任务板有未认领? → claim → WORK   │
    │    └ 60s 无活动 → SHUTDOWN           │
    └────────────┬────────────────────────┘
                 │ 超时
                 ▼
    ┌─────────────────────────────────────┐
    │             SHUTDOWN                 │
    │  清理 → 退出线程                      │
    └─────────────────────────────────────┘
```

### s20 综合: 所有机制合入一个循环

```
每轮循环前:
  1. cron_queue → 有定时任务? → 注入 [Scheduled] 消息
  2. consume_lead_inbox → 有队友消息? → 注入 history
  3. background_notification → 后台任务完成? → 注入 <task_notification>
  4. context compact → 压缩管线
  5. 组装 system prompt (memory + skills + MCP + teammates)

循环中:
  调用 LLM → 执行工具 → 结果追加 → 继续

循环后:
  Stop hooks → 清理
```

**关键设计**: cron_queue 和 inbox 是同时检查的。消息循环每轮先看定时任务、再看收件箱、再看后台通知。

---

## 3. CC 的 Workflow 工具 — 多子 Agent 编排

CC 有一个 **Workflow** 工具，是 learn-claude-code 教学版没覆盖的：

```python
# Workflow 工具：编排 N 个子 Agent，返回合并结果
result = run_workflow([
    {"agent": "code-reviewer",   "task": "审查 auth 模块"},
    {"agent": "security-auditor","task": "扫描安全漏洞"},
    {"agent": "doc-writer",      "task": "更新 API 文档"},
])
# 3 个子 Agent 并行执行，结果合并返回
```

对比 Subagent vs Workflow vs Agent Teams:

| 机制 | 生命周期 | 通信 | 用途 |
|---|---|---|---|
| **Subagent** (s06) | 一次性 | 只返回摘要 | 隔离复杂子任务 |
| **Workflow** | 编排 N 个 Subagent | 合并结果 | 并行审查/多角度分析 |
| **Agent Teams** (s15-17) | 持久队友 | 异步收件箱 | 长期团队协作 |

---

## 4. 其他多 Agent 框架对比

### AutoGen (59k⭐) — 微软

```
Agent A ──对话── Agent B
  │                   │
  └─────── 对话 ──────┘
        (通过 LLM 对话)
```

- 核心模式: Agent 之间通过**自然语言对话**协作
- 优势: 灵活，Agent 可以自由协商
- 劣势: 不可预测，token 消耗大，没有结构化协议

### CrewAI (54k⭐)

```python
# 角色扮演模式
crew = Crew(
    agents=[
        Agent(role="研究员", goal="找到信息"),
        Agent(role="写手", goal="写文章"),
    ],
    tasks=[
        Task(description="研究主题", agent="研究员"),
        Task(description="写文章", agent="写手"),
    ]
)
crew.kickoff()
```

- 优势: 简单直观，角色 + 任务
- 劣势: 静态编排，不是真正的自治团队

### LangGraph (35k⭐)

```python
# 图编排
graph = StateGraph(AgentState)
graph.add_node("researcher", research_node)
graph.add_node("writer", write_node)
graph.add_edge("researcher", "writer")
graph.compile()
```

- 优势: 灵活的有向图编排
- 劣势: 需要手动设计图结构

### 对比总结

| | CC/learn Teams | AutoGen | CrewAI | LangGraph |
|---|---|---|---|---|
| **通信** | 文件收件箱 (异步) | LLM 对话 (同步) | 任务委派 | 图边传递 |
| **协议** | request_id + 状态机 | 自由对话 | 角色定义 | 图结构 |
| **生命周期** | WORK/IDLE/SHUTDOWN | 无 | 无 | 无 |
| **持久化** | SQLite+文件 | 无 | 无 | 无 |
| **成熟度** | 生产验证 | 生产验证 | 生产验证 | 生产验证 |

---

## 5. 对我们自己的定位

### 5 Agent 团队架构设计

```
                 ┌──────────────────────────┐
                 │     Orchestrator Agent    │
                 │   (规划 → 拆解 → 协调)    │
                 │   权限：所有工具           │
                 └──────┬───────┬───────────┘
                        │       │
          ┌─────────────┤   +   ├──────────────┐
          │             │       │              │
          ▼             ▼       ▼              ▼
   ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
   │  编码    │ │  审查    │ │  测试    │ │  安全    │
   │  Agent   │ │  Agent   │ │  Agent   │ │  Agent   │
   │ 写代码    │ │ 审代码   │ │ 跑测试   │ │ 安全审计  │
   │ bash/r/w  │ │ read/glob│ │ bash     │ │ bandit   │
   └──────────┘ └──────────┘ └──────────┘ └──────────┘
        │            │           │            │
        └────────────┴─────┬─────┴────────────┘
                           │
                    ┌──────▼──────┐
                    │  MessageBus  │
                    │ (文件收件箱)  │
                    └─────────────┘
```

### 工作流

```
1. 用户说"给这个项目加认证功能"
2. Orchestrator 拆解任务:
   - 编码Agent: 写 auth 模块代码
   - 审查Agent: 审查代码质量    ← 并行
   - 测试Agent: 写并跑测试      ← 并行
   - 安全Agent: 扫描安全漏洞    ← 审查后
3. 各 Agent 通过 MessageBus 汇报进度
4. Orchestrator 每轮检查收件箱，协调
5. 全部完成 → 汇总报告
```

### 技术上怎么落地

1. **MessageBus** — 文件收件箱（抄 learn s15）
2. **Task 系统** — 依赖图任务板（抄 learn s12）
3. **协议** — request_id + 状态机（抄 learn s16）
4. **生命周期** — WORK/IDLE/SHUTDOWN（抄 learn s17）
5. **Orchestrator** — 复用现有的 loop_engine.py 作为 Lead

不抄 AutoGen（对话式太不可控），不抄 CrewAI（太静态），**直接对标 CC 的 Agent Teams 实现**。
