---
name: external-tools
description: "Proactively use when tasks require: debugging (debugger/pattern-mapper), code review (code-reviewer), planning (planner/roadmapper), verification (verifier), security audit (security-auditor), refactoring (code-fixer), documentation (doc-writer), UI audit (ui-auditor), or learning capture (learning-harvest/mempalace-curator). 51 specialized agents and skills pre-loaded — dispatches to the right tool by task type."
type: orchestrator
---

# External Tools — 外部特化 Agent 调度器

## 触发时根据任务类型调度到对应 Agent

| 任务类型 | 调度到 |
|---------|--------|
| 调试/错误排查 | [GSD Debugger](cycle-agent/external/gsd-gsd-debugger.md) (51KB expert) |
| 代码审查 | [GSD Code Reviewer](cycle-agent/external/gsd-gsd-code-reviewer.md) (17KB) |
| 安全审计 | [GSD Security Auditor](cycle-agent/external/gsd-gsd-security-auditor.md) |
| 规划/设计 | [GSD Planner](cycle-agent/external/gsd-gsd-planner.md) (49KB) |
| 验证/测试 | [GSD Verifier](cycle-agent/external/gsd-gsd-verifier.md) (49KB) |
| 重构/修复 | [GSD Code Fixer](cycle-agent/external/gsd-gsd-code-fixer.md) (37KB) |
| 文档生成 | [GSD Doc Writer](cycle-agent/external/gsd-gsd-doc-writer.md) (39KB) |
| UI审查 | [GSD UI Auditor](cycle-agent/external/gsd-gsd-ui-auditor.md) |
| 知识管理 | [Lattice Learning Harvest](cycle-agent/external/lattice-learning-harvest.md) |
| 设计蓝图 | [Lattice Design Blueprint](cycle-agent/external/lattice-design-blueprint.md) |
| Bug修复 | [Lattice Bug Fix](cycle-agent/external/lattice-bug-fix.md) (11KB) |
| 代码生成 | [Lattice Code Forge](cycle-agent/external/lattice-code-forge.md) |
| 安全编码 | [Lattice Secure Coding](cycle-agent/external/lattice-secure-coding.md) |
| 测试质量 | [Lattice Test Quality](cycle-agent/external/lattice-test-quality.md) |
| 安全重构 | [Lattice Refactor](cycle-agent/external/lattice-refactor.md) (12KB) |

## 使用方式
用户说"debug这个"/"审查这段代码"/"审计安全" → 自动加载对应的外部 Agent → 执行 → 返回结果

## 文件路径
所有文件: `skills/cycle-agent/external/gsd-*.md` (34个) + `lattice-*.md` (9个)
完整索引: `skills/cycle-agent/external-index.md`
整合报告: `skills/cycle-agent/external/INTEGRATION-REPORT.md`
