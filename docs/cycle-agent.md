# Cycle-Agent — 推理循环编排系统

> v3.0 | 2026-06-17 | 融合 10 个外部资源

## 设计目标

不是另一个 skill，是**元编排器**。将问题解决分解为 8 个阶段，每阶段有明确 Gate 条件。借鉴全网顶级开源项目精华。

## 8 阶段循环

```
Phase 1  🩺 诊断 ──── 问题收集 → 根因分析 → 影响评估
  ↓
Phase 2  🎨 设计 ──── 架构设计 → 接口定义 → DDD建模
  ↓
Phase 3  💻 编码 ──── TDD先行 → 增量实现 → 并行执行
  ↓
Phase 4  👁️ 审核 ──── [8路并行审查] ← 不通过回退P3/P2
  ↓
Phase 5  ✅ 验证 ──── 单元/集成/E2E/性能基准
  ↓
Phase 6  🐛 调试 ──── fix-from-error → 回归验证 [回P5]
  ↓
Phase 7  ⚡ 优化 ──── 性能/资源/代码精简
  ↓
Phase 8  📚 知识库 ── 决策记录 → 上下文压缩 → 记忆更新
  ↓
  [循环直到通过所有关卡]
```

## 8 路并行审查 (Phase 4)

借鉴 Ring 的并行审查协议：

```
同时启动:
  R1 架构审查 ── 设计模式/架构一致性
  R2 逻辑审查 ── 领域逻辑/边界条件
  R3 安全审查 ── OWASP/CWE/密钥/供应链 (借鉴 claude-cybersecurity)
  R4 测试审查 ── 覆盖率/边界/反模式
  R5 性能审查 ── 热点/资源配置
  R6 AI痕迹审查 ── 避免AI写作模式 (avoid-ai-writing)
  R7 对抗审查 ── 跨模型批评 (ARIS模式)
  R8 死代码审查 ── 废弃代码/依赖链
```

总耗时 ~20s (最慢的一个)，从串行的几分钟降到并发。

## 10 门关卡

| Gate | Phase | 通过条件 |
|------|-------|---------|
| G1 | 诊断 | 问题清单被确认 + 根因明确 |
| G2 | 设计 | 设计方案通过架构审核 |
| G3 | 编码 | TDD 红绿完成 + 测试覆盖 > 80% |
| G4 | 审核 | 8路审查无 Critical/High |
| G5 | 验证 | 全部测试通过 + 边界覆盖 |
| G6 | 调试 | 错误已修复 + 回归通过 |
| G7 | 优化 | 基准提升 > 20% |
| G8 | 知识库 | 关键信息已持久化 |

## 借鉴的外部资源

| 资源 | 整合到 | 核心机制 |
|------|--------|---------|
| ARIS (12.2k⭐) | Phase 4 R7 | 跨模型对抗审稿 |
| Ring (197⭐) | Phase 4 全部 | 8路并行审查协议 |
| night-market (309⭐) | Phase 3+6 | TDD强制 + fix-from-error |
| Lattice (135⭐) | Phase 2 | 设计先行管线 + 活上下文 |
| claude-cyber (151⭐) | Phase 4 R3 | 8路安全审计 |
| GSD Core | 全局 | 5步相位环 + Spec驱动 |
| Claude Code原生 | 全局 | Sub-agents/Hooks/Skills |
| Codex CLI | Phase 3 | 多模型 + MCP |

## 快捷路径

```
完整循环:  P0→P1→P2→P3→P4→P5→P6/回退→P7→P8
快速编码:  P1→P3→P5→P8
审查模式:  P4→P5→P6→P8
调试模式:  P1→P6→P5→P8
优化模式:  P1→P7→P5→P8
```

## 文件

| 文件 | 用途 |
|------|------|
| `skills/cycle-agent/SKILL.md` | 主编排器 (321行) |
| `skills/cycle-agent/omni-architecture.md` | 架构设计 |
| `skills/cycle-agent/external-index.md` | 外部资源清单 |
| `skills/cycle-agent/capability-scanner.py` | 能力注册 |
| `skills/cycle-agent/healthcheck.py` | 健康检查 |
| `skills/cycle-agent/kb-retrieve.py` | 知识检索 |
| `skills/cycle-agent/skills/cycle-diagnose.md` | Phase 1 诊断技能 |
