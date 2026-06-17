---
name: cycle-agent
description: "Use when the user needs multi-step reasoning, complex problem solving, code review, debugging, optimization, system health checks, or iterative improvement. Triggers on: 审查/审核/调试/优化/重构/压缩/体检/检查/修复/设计架构"
---

# Cycle-Agent — 推理循环编排系统

**快速触达**: 直接说"审查代码"/"调试错误"/"优化性能"/"帮我重构"/"设计架构"/"全面检查"

## 8 阶段循环

需要多步推理时按 8 阶段执行，每阶段有 Gate：

```
诊断(Phase1) → 设计(Phase2) → 编码(Phase3) → 审核(Phase4)→ 验证(Phase5)→ 调试(Phase6)→ 优化(Phase7)→ 知识库(Phase8)
                                 ↓ 不通过 ↑              ↓ 不通过 ↑
```

## 快捷入口

| 用户说 | 进入阶段 | 资产位置 |
|-------|---------|------|
| "全面检查/体检" | Phase 1 诊断 | skills/cycle-diagnose.md ✅ |
| "设计/架构" | Phase 2 设计 | external/lattice-design-blueprint.md, external/gsd-gsd-planner.md |
| "写代码/实现" | Phase 3 编码 | external/lattice-code-forge.md, external/gsd-gsd-executor.md |
| "审查/Review" | Phase 4 审核 | external/lattice-review.md, external/gsd-gsd-code-reviewer.md |
| "测试/验证" | Phase 5 验证 | external/lattice-test-quality.md, external/gsd-gsd-verifier.md |
| "debug/报错/调试" | Phase 6 调试 | external/lattice-bug-fix.md, external/gsd-gsd-debugger.md |
| "优化/重构/性能" | Phase 7 优化 | external/lattice-refactor.md |
| "压缩/记录/总结" | Phase 8 知识库 | external/lattice-learning-harvest.md, context-compression skill |

**用法**：触发对应阶段时，先 `file_read` 读取右列文件作为方法论再开始；多文件时挑一个最贴合的。

## 8路并行审查 (Phase 4)
同时启动: 架构/逻辑/安全/测试/性能/AI痕迹/死代码 — 总耗时 ~20s

## 命令行工具
```bash
python3 skills/cycle-agent/healthcheck.py    # 一键体检
python3 skills/cycle-agent/kb-retrieve.py search "问题"  # 知识+external 双路检索
python3 skills/cycle-agent/capability-scanner.py  # 能力扫描
python3 skills/cycle-agent/build-index.py    # 重建 external 索引
python3 skills/context-compression/compress.py status  # 压缩状态
```

## 按需加载 external 资源
不要预读 51 个 md（共 1.1MB）。流程：
1. 用户提问 → `kb-retrieve.py search <关键词>` 找出相关参考
2. 看返回的 `[Px]` 阶段标签判断属于哪个 cycle 阶段
3. 只 `file_read` 真正用到的 1-2 个文件作为方法论

## 已加载外部资源 (51文件, 1.1MB)
GSD Core(34 Agent) + Lattice(9技能) + Ring + night-market → external/

完整架构文档见 [omni-architecture.md](omni-architecture.md) | 整合报告见 [external/INTEGRATION-REPORT.md](external/INTEGRATION-REPORT.md)
