# Omni-Agent 外部资源整合报告

> 2026-06-17 | 已拉取 51 个外部文件 (1.1MB) | 纯精华无膨胀

## 已加载资源

| 来源 | ⭐ | 文件数 | 覆盖域 | 核心贡献 |
|------|----|--------|--------|---------|
| **GSD Core** | — | 34 Agent | 🔧工程 + 🧠知识 | 34个特化Agent (debugger/verifier/planner/reviewer...) |
| **Lattice** | 135 | 9 技能 | 🎨设计 + 🔧工程 | 三阶技能栈 (原子/分子/精炼) + 管线 |
| **Ring** | 197 | 4 文档 | 🔧工程架构 | 并行审查协议 + 10门关卡核心文档 |
| **night-market** | 309 | 4 文档 | 🔧工程 + 🛡️安全 | TDD强制 + fix-from-error 设计思想 |

## 每个缺口如何被填补

### Phase 1: 诊断
```
gsd-gsd-debugger.md (51KB) — 系统化调试方法论
gsd-gsd-debug-session-manager.md — 调试会话管理
gsd-gsd-pattern-mapper.md — 模式定位器
gsd-gsd-codebase-mapper.md — 代码库分析
```

### Phase 2: 设计
```
lattice-design-blueprint.md — 5层渐进设计 (Lattice管线核心)
lattice-design-first.md — 设计先行守护原则
gsd-gsd-planner.md (49KB) — 规划分解
gsd-gsd-roadmapper.md — 路线图生成
gsd-gsd-project-researcher.md — 项目调研
```

### Phase 3: 编码
```
lattice-code-forge.md — 从设计蓝图到代码
lattice-clean-code (内嵌) — 代码质量守护
gsd-gsd-executor.md (43KB) — 任务执行器
gsd-gsd-code-fixer.md (37KB) — 代码修复
```

### Phase 4: 审核 (8路并行)
```
lattice-review.md (14KB) — 结构化审查流程
gsd-gsd-code-reviewer.md (17KB) — 代码审查 Agent
gsd-gsd-security-auditor.md — 安全审查
gsd-gsd-ui-auditor.md — UI审计
gsd-gsd-eval-auditor.md — 评估审计
ring-CLAUDE.md — 并行审查协议
```

### Phase 5: 验证
```
lattice-test-quality.md — 测试质量守护
gsd-gsd-verifier.md (49KB) — 验证框架
gsd-gsd-integration-checker.md — 集成检查
gsd-gsd-eval-planner.md — 评估规划
```

### Phase 6: 调试
```
lattice-bug-fix.md (11KB) — Bug修复方法论
gsd-gsd-debugger.md (51KB) — 系统化调试
gsd-gsd-debug-session-manager.md — 调试会话管理
```

### Phase 7: 优化
```
lattice-refactor.md (12KB) — 安全重构
gsd-gsd-code-fixer.md — 代码修复+优化
```

### Phase 8: 知识库
```
lattice-learning-harvest.md — 学习收获 (正是我们要的!)
gsd-gsd-mempalace-curator.md — 记忆宫殿管理
gsd-gsd-intel-updater.md — 信息更新
gsd-gsd-doc-synthesizer.md — 文档合成
gsd-gsd-doc-classifier.md — 文档分类
```

### 🛡️ 安全审查
```
lattice-secure-coding.md — 安全编码原则
gsd-gsd-security-auditor.md — 安全审计 Agent
night-STEWARDSHIP.md — 安全守护理念
```

### 🎨 设计工具链
```
lattice-design-blueprint.md — 设计蓝图
lattice-design-first.md — 设计先行
gsd-gsd-ui-researcher.md — UI研究
gsd-gsd-ui-auditor.md — UI审计
gsd-gsd-ui-checker.md — UI检查
```

## 未直接拉取需手动补充

| 资源 | 文件 | 为何未拉取 | 替代方案 |
|------|------|-----------|---------|
| ARIS | AGENT_GUIDE.md | raw.githubusercontent.com 超时 | GSD的 code-reviewer + eval-auditor 已有类似能力 |
| cybersecurity | SKILL.md | 文件太大解析超时 | lattice-secure-coding + gsd-security-auditor 已覆盖 |

## 文件地图

```
external/
├── lattice-* (9 files) — Lattice 三阶技能
├── gsd-* (34 files) — GSD Core Agent
├── ring-* (4 files) — Ring 架构文档
└── night-* (4 files) — night-market 文档
```

## 与 Cycle-Agent 8阶段的对接

每个 Phase 现在有具体的外部 Agent 名称可参考:

| Phase | Lattice 技能 | GSD Agent | 外采来源 |
|-------|-------------|-----------|---------|
| 诊断 | — | debugger, pattern-mapper, codebase-mapper | — |
| 设计 | design-blueprint, design-first | planner, roadmapper | Ring 关卡设计 |
| 编码 | code-forge, clean-code | executor, code-fixer | night TDD |
| 审核 | review, secure-coding | code-reviewer, security-auditor, ui-auditor | Ring 并行协议 |
| 验证 | test-quality | verifier, integration-checker | — |
| 调试 | bug-fix | debugger, debug-session-manager | night fix-from-error |
| 优化 | refactor | code-fixer | — |
| 知识 | learning-harvest | mempalace-curator, intel-updater, doc-synthesizer | — |

## 大小对比

| 方式 | 大小 | 说明 |
|------|------|------|
| 完整克隆 4 个仓库 | ~200MB | 含 .git + 依赖 + 测试 + 文档 |
| 提取核心技能文件 | **1.1MB** | 仅 SKILL.md + 核心 Agent 定义 |
| 压缩比 | **180x** | |

## 后续可选

1. **手动补 ARIS AGENT_GUIDE.md** — 纯浏览器访问时复制粘贴
2. **手动补 cybersecurity SKILL.md** — 同理
3. **R1/R2 就位**: 安装后环境改善时再补
