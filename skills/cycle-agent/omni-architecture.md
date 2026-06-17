# Omni-Agent — 架构现状与规划

> 这份文档**只描述当前真实状态**，不画饼。规划部分清楚标注 "待实现"。
> 最后审计: 2026-06-17

## 概念
Omni-Agent 是 Minis 在 cycle-agent 之上的**能力组织层**，不是单独运行的服务。
本质：一份**已知能力清单 + 一组按 8 阶段调用的提示词资产**。

---

## 实际架构（当前真实状态）

```
┌─────────────────────────────────────────────────────────┐
│  cycle-agent/SKILL.md (主入口)                            │
│  ├─ 8 阶段循环 (诊断→设计→编码→审核→验证→调试→优化→知识)  │
│  └─ 触发词路由表                                          │
└──────┬──────────────┬──────────────┬─────────────────────┘
       │              │              │
       ▼              ▼              ▼
   提示词资产        外部参考         运行时工具
  (knowledge/)      (external/)     (*.py)
       │              │              │
   6 个 md 文件     51 个 md 文件   3 个脚本
                  (1.1MB 仅参考)  health/scan/kb
```

---

## 8 阶段抽象映射（统一术语）

避免在 cycle-agent / GSD / Lattice / Ring 之间切换造成混乱：

| Cycle 阶段 | GSD 5 步 | Lattice 三阶 | 主用 external 资产 |
|----|----|----|----|
| 1 诊断 | Discuss | 原子守护 | gsd-debugger / gsd-pattern-mapper |
| 2 设计 | Plan | 分子工作流 | lattice-design-blueprint / gsd-planner |
| 3 编码 | Execute | 分子工作流 | lattice-code-forge / gsd-executor |
| 4 审核 | (Verify-1) | 精炼访谈 | lattice-review / gsd-code-reviewer |
| 5 验证 | Verify | 精炼访谈 | lattice-test-quality / gsd-verifier |
| 6 调试 | (循环回 Plan) | 原子守护 | lattice-bug-fix / gsd-debugger |
| 7 优化 | (循环回 Execute) | 精炼访谈 | lattice-refactor |
| 8 知识库 | Ship | 精炼访谈 | lattice-learning-harvest / gsd-mempalace-curator |

**主轴是 8 阶段**，其他三套都是可选战术。Agent 路由时只看左列。

---

## 8 大能力域 — 已实现 vs 规划中

### ✅ 已实现（生产可用）
| 域 | 实际产物 | 备注 |
|---|---|---|
| 🔧 工程 | external 51 文件 + cycle-diagnose | 唯一充实的域 |
| 🧠 知识管理 | kb-retrieve.py (关键词检索) + 6 个 KB 条目 | 只支持关键词，不是真语义 |

### 🟡 部分可用（基础设施在，但提示词缺）
| 域 | 现状 | 缺什么 |
|---|---|---|
| 🛡️ 安全 | lattice-secure-coding + gsd-security-auditor | 没有 OWASP 检查清单提示词 |
| 📝 文档 | gsd-doc-writer/synthesizer/verifier | 没有桥接到 8 阶段的入口 |

### ⚪ 规划中（按需创建，不预先建空目录）
| 域 | 触发条件 | 待补内容 |
|---|---|---|
| 🎨 创意设计 | 用户要求 logo/海报/UI/室内/建筑 | prompt 模板 + 风格库 |
| 📊 数据 | 用户要求分析/可视化 | 报告模板 + 图表选型 |
| 🎬 影视创作 | 用户要求剧本/分镜/视频 | 剧本结构 + 分镜模板 |
| 🔬 研究 | 用户要求文献/竞品/趋势 | 调研模板 + 提取框架 |

**原则**：用户**真正提出需求**时再写对应 prompt 模板存入 `knowledge/prompts/`，不预先画饼。

---

## 自学习机制（现实版）

### 现实约束
- Minis 是 **agent-on-user-trigger** 模式
- app 后台时**没有任何方式**自动调起 LLM
- alarm/cron 只能触发系统通知，无法触发 agent 推理

### 实际可做的
| 机制 | 实现方式 | 状态 |
|---|---|---|
| L1 即时学习 | 任务结束后由 Agent 主动调用 `memory_write` 或 `kb-retrieve.py add` | ✅ 已就绪，靠 Agent 自觉 |
| L2 跨会话回忆 | 新会话开始时由系统 inject 最近 daily logs + GLOBAL.md | ✅ 平台已实现 |
| L3 自主探索 | ❌ **平台不支持，已删除** | — |

### 任务结束时 Agent 的自觉清单
- 产生新模式 → `kb-retrieve.py add patterns ...`
- 产生新决策 → `kb-retrieve.py add decisions ...`
- 用户偏好 → `memory_write` (写入 daily log)
- 全局规范 → 提议用户加到 GLOBAL.md（不直接写）

---

## 文件结构

```
/var/minis/skills/cycle-agent/
├── SKILL.md              ← 主入口 + 8 阶段路由
├── omni-architecture.md  ← 本文件
├── external-index.md     ← external 资源索引
├── healthcheck.py        ← 体检
├── capability-scanner.py ← 能力扫描
├── kb-retrieve.py        ← 知识检索
├── skills/               ← 阶段专用提示词（目前只有 cycle-diagnose）
└── external/             ← 51 个外部参考 md（按需读，不预加载）

/var/minis/knowledge/
├── index.md
├── concepts/   patterns/   decisions/   prompts/
└── (按需创建 design-templates 等)
```

---

## 已知局限（不假装解决）

1. **kb-retrieve 不是真语义** — 只是关键词命中数。中文不分词。
2. **external 51 文件不会自动加载** — Agent 只在用户问题命中关键词时才该 grep 它们。
3. **healthcheck Git 检查只看未提交数** — 不会真去 commit。
4. **L3 自主探索已删除** — 平台限制，重启 app 后无法触发。
5. **dashboard.html 是静态展示** — 不会自动更新数据。

---

## 改动审计

- 2026-06-17 P0 — 删除字面命名脏目录、修复 video_input typo、Git 检查纳入评分、清空幽灵 KB 条目
- 2026-06-17 P1 — 重写本文件对齐现实、合并三套抽象到 8 阶段映射表、删除 L3 自主探索
