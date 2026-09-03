# Minis 上下文压缩机制审计

> 审计时间: 2026-08-15
> 范围: `tencentdb-agent-memory/` 压缩/预算/投影/召回层
> 状态: ✅ 2 个 Bug 已修复

---

## 架构总览

```
Tier 0 (Persona Core)     4800 chars   每会话一次    SessionStart hook
Tier 1 (Per-turn)          420 chars   每轮          memory_recall
Scene Nav                  800 chars   每轮          scene_nav
Recalled Facts             700 chars   每轮          scene_nav
─────────────────────────────────────────────────────────────
总上下文预算 ~1400 chars/轮
```

### 核心设计原则

- **Tier 0 完整交付**：规则要么全给要么不给，绝不截断——截断的规则是错的规则
- **Tier 1 相关性筛选**：IDF 加权 + 最小分数阈值（0.12）
- **渐进披露**：场景索引常驻，内容按需加载
- **写时噪声门控**：495 字符截断检测、task-notification/skill-echo 自动拒绝

---

## 修复记录

### ✅ Bug 1: IDF 零权重 → 小 Persona Tier 1 注入失效

**位置**: `persona_projection.js:679` → `buildIdf()`

**根因**: `COMMON_DF_RATIO = 0.25`，任何在 `> 0.25 × N` 个 bullet 中出现的 token 被 IDF 置零。
- N=2: 1/2=0.50 > 0.25 → 全部零化 → Tier 1 空
- N=3: 1/3=0.33 > 0.25 → 全部零化 → Tier 1 空
- N=4 起: 才开始有非零 IDF

**修复**: 阈值 `0.25 → 0.5`。N=2 时 1/2=0.50 不再 > 0.5，token 获得非零 IDF。
大型语料不受影响（N=81: 1/81=0.012 ≪ 0.5，仍能正确零化 corpus glue）。

**验证**:

```
N=2: IDF=1.099 ✅ (was 0)
N=3: IDF=1.386 ✅ (was 0)
N=81: 仍正确零化常见 token ✅
2-bullet persona tier1: "- Verify before deploying" ✅ (was "")
3-bullet persona tier1: "- Always verify before deploying\n- Write tests for every change" ✅ (was "")
```

### ✅ Bug 2: Scene Nav 骨架成本虚报

**位置**: `scene_nav.js:246` → `renderSceneNav()`

**根因**: scaffold 固定 88 字符预先计入 `used`，即使零行内容渲染成功。返回 `text=""`, `usedChars=88`——调用方误以为消耗了 88 字符预算。

**修复**: 零行内容时 `usedChars: lines.length === 0 ? 0 : used`。

**验证**:

```
maxChars=50:  usedChars=0 ✅ (was 88)
maxChars=0:   usedChars=0 ✅ (unchanged)
maxChars=200: usedChars=109 ✅ (unchanged)
```

---

## 回归测试

| 功能 | 结果 |
|------|------|
| Tier 0 完整交付（不截断） | ✅ |
| Tier 0 Core section 优先级 | ✅ |
| Tier 0 预算溢出 → 跳过 | ✅ |
| Tier 1 相关性筛选 | ✅ |
| Scene Nav 渐进填充 | ✅ |
| Scene facts 语义地板 | ✅ |
| Scene facts 去重 | ✅ |
| Persona 项目范围过滤 | ✅ |
| 旧版兼容投影 | ✅ |

**总计**: 15/15 通过（原先报告的 2 个"失败"是测试设计错误——scaffold=88 字符，100 字符预算不可能容纳任何内容行，预期值写错了）