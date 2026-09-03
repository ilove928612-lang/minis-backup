# 架构图 —— 五端三层闭环全景

> 纯 ASCII 图，终端可直接查看。三张图：①五端全景 ②vloop 三层闭环 ③workflow-loop 自动路由。

---

## 图 1：五端全景（部署拓扑）

```
┌────────────────────────────────────────────────────────────────────────────┐
│                          用户（Jonny.z）                                     │
│              "实现 X" / "跑完再叫我" / "修这个 bug"                            │
└──────────────────────────────────┬─────────────────────────────────────────┘
                                   │
   ┌─────────────┬─────────────┬───┴─────┬─────────────┬─────────────┐
   ▼             ▼             ▼         ▼             ▼
┌────────────┐ ┌────────────┐ ┌────────┐ ┌────────────┐ ┌────────────┐
│ Claude Code│ │   Codex    │ │  Grok   │ │Claw/OpenClaw│ │   Hermes   │
│ ~/.claude/ │ │ ~/.codex/  │ │~/.grok/ │ │~/.openclaw/ │ │$HERMES_HOME │
├────────────┤ ├────────────┤ ├────────┤ ├────────────┤ ├────────────┤
│ workflow-  │ │ workflow-  │ │workflow-│ │ workflow-  │ │ workflow-  │
│ loop       │ │ loop       │ │ loop    │ │ loop       │ │ loop       │
│ harness-   │ │ harness-   │ │harness- │ │ harness-   │ │ harness-   │
│ work       │ │ work       │ │ work    │ │ work       │ │ work       │
│ superpowers│ │ superpowers│ │superpow-│ │ superpowers│ │ superpowers│
│ 链(5)      │ │ 链(5)      │ │ ers(5)  │ │ 链(5)      │ │ 链(5)      │
│ vloop      │ │ vloop      │ │ vloop   │ │ vloop      │ │ vloop      │
│ ponytail   │ │ three-     │ │curate-  │ │            │ │ ponytail   │
│ 插件       │ │ layer-loop │ │research │ │            │ │ MEMORY.md  │
│            │ │ ponytail   │ │self-    │ │            │ │ USER.md    │
│            │ │ 插件       │ │improv.  │ │            │ │            │
├────────────┤ ├────────────┤ ├────────┤ ├────────────┤ ├────────────┤
│ 大任务→    │ │ 大任务→    │ │大任务→  │ │ 大任务→    │ │ 大任务→    │
│ vloop      │ │ vloop 三层 │ │vloop    │ │ vloop      │ │ vloop L1→L2│
│ 三层闭环   │ │ 闭环       │ │三层闭环 │ │ 三层闭环   │ │ →L3 完整   │
└────────────┘ └────────────┘ └────────┘ └────────────┘ └────────────┘
   │             │             │         │             │
   └─────────────┴──────┬──────┴─────────┴─────────────┘
                               ▼
                   ┌─────────────────────┐
                   │  harness-engineering │  ← 唯一权威源（repo）
                   │  practice/02-        │     install-harness.sh 分发
                   │  workflow-loop-      │     curate-research +
                   │  routing/SKILL.md    │     harness-workflow +
                   └─────────────────────┘     workflow-loop +
                                                vloop + superpowers 链
```

---

## 图 2：vloop 三层闭环（核心架构）

```
┌─────────────────────────────────────────────────────────────────┐
│  L3 人类闭环（节奏：小时~天）                                       │
│  review 分支/报告 → 批准 | 改需求(PRD) | 打回                       │
│  ▲ AWAITING_HUMAN.md + 验收报告 + 通知      ▼ PRD diff → 重生成队列  │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │  L2 产品验收重设计闭环（节奏：每里程碑；重设计 ≤3 轮）              │ │
│ │  judge(异构 backend, 只读) 逐条判验收标准 → pass 翻棘轮           │ │
│ │  ▲ L1 完成声明 + verdict     ▼ fail: 判决证据 → replan → 新计划   │ │
│ │ ┌─────────────────────────────────────────────────────────┐ │ │
│ │ │  L1 计划执行闭环（节奏：每任务一轮，新鲜上下文）                │ │ │
│ │ │  读 plan → 取一个任务 → 实现 → 反压门(build/test/lint)      │ │ │
│ │ │  → verdict.json → 绿则 commit（棘轮）→ 下一轮               │ │ │
│ │ │  熔断：3 轮无 diff / 5 轮同错误签名 / 预算线                  │ │ │
│ │ └─────────────────────────────────────────────────────────┘ │ │
│ └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘

数据流（单向棘轮）：
  需求(PRD) → 计划(plan) → 任务（一轮一个）
  git commit（L1 棘轮）→ judge 签字 passes:true（L2 棘轮）→ 人类批准（L3 棘轮）

角色（核心三角色 + 人类）：
  planner（写 plan.md）→ executor（一轮一任务）→ judge（异构只读验收）
       ↑______________________↑______________________↓
                   ≤3 轮 redesign 仍败 → L3 人类

可选角色（loop.json backends.<role> 激活）：
  vetter → [tester→executor]×N → qa → judge → hunt → redteam → deslop → harvest → summarize → human

熔断器：
  3 轮无 diff / 5 轮同错误签名 → replan → L3
  idle 600s 无输出（退出码 125）| 单轮超时 1800s（124）
  max_wall_hours 12h | budget_usd | review_patience 2 轮

状态文件（.vloop/，文件系统即记忆）：
  loop.json · prd.json · plan.md · progress.md · AGENT.md
  state.json · verdict.json · AWAITING_HUMAN.md · decisions.md · runs/iter-N/
```

---

## 图 3：workflow-loop 自动路由（新闭环架构）

```
                   用户请求（任意端）
                          │
                          ▼
        ┌─────────────────────────────────┐
        │      workflow-loop 路由判定       │ ← 唯一路由决策点（SKILL.md ~50 行）
        │  description 自动触发，零命令输入   │
        └─────────────────────────────────┘
      │                  │                │
      ▼                  ▼                ▼
┌───────────────┐  ┌───────────────┐  ┌──────────────────┐
│ 小任务 ≤2 文件  │  │ 大任务/无人值守 │  │ 查询/探索/单行    │
│               │  │ 3+ stories    │  │                  │
│ superpowers 链│  │ PRD/spec      │  │ 不触发闭环        │
│               │  │               │  │ 直接回答          │
│ brainstorming │  │ vloop 协议    │  │                  │
│ → writing-    │  │ L1 execute →  │  │                  │
│   plans       │  │ L2 judge →    │  │                  │
│ → tdd         │  │ L3 human      │  │                  │
│ → code-review │  │               │  │                  │
└───────────────┘  └───────────────┘  └──────────────────┘
      │                  │                      │
      └──────────────────┴──────────────────────┘
                          │
                          ▼
              ponytail hook（pre_llm_call）
              全程叠加，不参与路由，永远在线

防打架五规则：
  1. 每任务只走一条链（另一链 skill 不加载）
  2. vloop 大任务优先（superpowers plan 让位）
  3. ponytail 是 hook 不参与路由
  4. 不推销 vloop（已授权自动路由）；L3 硬闸门永远等人
  5. vloop 免命令 setup（合理默认值生成 loop.json + prd.json）

依赖状态（2026-08-14 对齐后，5 端全装）：
  vloop：5 端全装 → 大任务一律走 vloop 三层闭环
  superpowers 链：5 端全装 → 小任务走 superpowers 链
  ponytail：仅 hook 能力端（Claude/Codex/Hermes）
  Codex 另存 three-layer-loop 插件（与 vloop 共存）
  L3 闸门（merge/deploy/delete）在任何端都保留
```

---

## 图 4：记忆注入流（三机制叠加）

```
┌─ vloop（大任务时）──────────────────────────────────────────┐
│  每轮 L1 迭代：新鲜上下文                                    │
│    {{PLAN}} + {{PROGRESS_TAIL}} + {{AGENT_MD}}             │
│    + {{GATE_FEEDBACK}} → 注入 PROMPT-implement.md          │
│  状态记忆：.vloop/ 文件 + git log（不靠会话/LLM 记忆）        │
└────────────────────────────────────────────────────────────┘
          ↕ 叠加
┌─ ponytail（每次 LLM 调用前）────────────────────────────────┐
│  pre_llm_call hook → 注入懒人 ladder 指令到系统提示词         │
│  模式：off/lite/full/ultra（config.json 持久化）             │
└────────────────────────────────────────────────────────────┘
          ↕ 叠加
┌─ workflow-loop（任务开始时一次）─────────────────────────────┐
│  skill description 匹配 → 注入路由表 + 防打架规则 + 降级表    │
└────────────────────────────────────────────────────────────┘
          ↕ 叠加
┌─ 平台常驻记忆（每会话）──────────────────────────────────────┐
│  Hermes: memories/MEMORY.md + USER.md（自动注入）           │
│  Claude: CLAUDE.md | Codex/Grok/Claw: AGENTS.md         │
└────────────────────────────────────────────────────────────┘
```
