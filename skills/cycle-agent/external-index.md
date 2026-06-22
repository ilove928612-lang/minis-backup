# 外部资源索引 — Cycle-Agent 可用的开源技能和 Agent

> 更新: 2026-06-17 | 已加载 51 个文件 (1.1MB)

## 加载状态

| # | 资源 | ⭐ | 文件数 | 状态 |
|---|------|----|--------|------|
| R1 | **ARIS** | 12.2k | — | ⚠️ 待手动补 (raw.githubusercontent 超时) |
| R2 | **Ring** | 197 | 4 | ✅ 已加载 (ARCHITECTURE/CLAUDE/MANUAL/README) |
| R3 | **night-market** | 309 | 4 | ✅ 已加载 (CONSTITUTION/STEWARDSHIP/README/CHANGELOG) |
| R4 | **Lattice** | 135 | 9 | ✅ 已加载 (9个核心技能: code-forge/review/bug-fix/refactor/design...) |
| R5 | **claude-cybersecurity** | 151 | — | ⚠️ 已用 lattice-secure-coding + gsd-security-auditor 替代 |
| R6 | **GSD Core** | — | 34 | ✅ 已加载 (34个特化Agent, 覆盖全部8阶段) |

## 按需下载策略
### 已加载资源 (51文件, 1.1MB)
- **GSD Core**: 34 Agent — debugger/verifier/planner/executor/reviewer/security...
- **Lattice**: 9 技能 — code-forge / review / bug-fix / refactor / design-blueprint / secure-coding / test-quality / learning-harvest / design-first

### 网络环境不好时的手动加载方式
```bash
# 如果 raw.githubusercontent.com 超时，在浏览器中打开:
# https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/AGENT_GUIDE.md
# https://raw.githubusercontent.com/AgriciDaniel/claude-cybersecurity/main/skills/cybersecurity/SKILL.md
# 复制粘贴内容到:
# /var/minis/skills/cycle-agent/external/aris-AGENT_GUIDE.md
# /var/minis/skills/cycle-agent/external/cybersecurity-SKILL.md
```

## 各资源核心提取

### R1: ARIS — 对抗审稿
机制: 两个不同模型互相审稿 → 打破自审盲区
适用于: Phase 4 审核 (跨模型批评)
替代: GSD code-reviewer + eval-auditor

### R2: Ring — 并行审查协议 (已加载)
文件: CLAUDE.md (89技能+38Agent定义)
适用于: 全局 Agent 设计参考

### R3: night-market — TDD强制 (已加载)
文件: CONSTITUTION.md (设计原则)
适用于: Phase 3 编码 + Phase 6 调试

### R4: Lattice — 三阶技能栈 (已加载 9个核心)
机制: 原子(守护原则) → 分子(工作流) → 精炼(访谈)
每个 Phase 有对应的 Lattice 技能

### R5: claude-cybersecurity — 安全审计 (已替代)
用 lattice-secure-coding.md + gsd-security-auditor.md 覆盖

### R6: GSD Core — 5步相位环 (已加载 34个Agent)
机制: Discuss → Plan → Execute → Verify → Ship
34个特化Agent覆盖全部8阶段

## 详细文件地图
见 [INTEGRATION-REPORT.md](minis://skills/cycle-agent/external/INTEGRATION-REPORT.md)
