# loop-engineering 上下文压缩审计

> 审计时间: 2026-08-15
> 范围: `loop-engineering/` 全部代码 + 证据追踪系统

---

## 结论：没有上下文压缩机制

| 检查项 | 状态 |
|--------|------|
| Token 预算控制 | ❌ 不存在 |
| 上下文窗口管理 | ❌ 不存在 |
| 消息历史截断/摘要 | ❌ 不存在 |
| `prune_stale_reads` 只清理 `stale_reads`，不清理 `unverified`/`verified` | ⚠️ 有缺陷 |

---

## 详细分析

### 1. `prune_stale_reads` 名不副实

**问题**: 方法名暗示"清理过期读"，实际只裁剪 `stale_reads` 集合，对 `unverified` 和 `verified` 完全无影响。

**实测**: 500 个未读回的写入后，`unverified=501`，`prune_stale_reads(100)` 后仍是 501——完全不受影响。

**影响**: 批量写入场景（如重构涉及大量文件）中，`unverified` 无界增长。

### 2. 200 轮模拟实测

```
After 200 turns of realistic activity:
  verified: 5 entries
  unverified: 1 entries
  stale_reads: 1
  _last_content_hashes: 6
  total entries: 7
```

正常交互下（写后立即读回），证据字典保持在个位数——**自然有界**。

### 3. `guidance_for_model` 有效但有上限隐患

- 有 stale/未验证操作时返回警告（151 chars 实测）
- 但 `summary()` 包含完整 key 列表，在 500+ 个未验证条目时会变得很长
- 没有 `max_entries` 或 `token_budget` 参数

### 4. 无 token 预算概念

整个 skill 的代码、文档、SKILL.md 中，没有任何 `token` / `budget` / `limit` 相关的约束。系统依赖 LLM 自身处理上下文，不做主动管理。

---

## 建议

| 优先级 | 改进 | 理由 |
|--------|------|------|
| 🔴 | `prune_stale_reads` 应同时清理 `unverified`（保留最近 N 条） | 批量操作时无界增长 |
| 🟡 | `summary()` / `guidance_for_model()` 添加 `max_entries` 参数 | 防止超长输出污染上下文 |
| 🟢 | SKILL.md 添加上下文管理最佳实践 | 文档层提醒 |
| ⚪ | 未来可考虑 token 预算感知层 | 当前非紧急，正常使用场景无问题 |