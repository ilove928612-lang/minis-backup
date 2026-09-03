# Three-Layer Loop 架构状态（2026-08-12 更新）

## 背景

`agent/three_layer_loop.py` 是 Hermes Agent 的意图→路由→执行三层指导框架。
2026-08-10 审查曾误判为"死代码/broken shim"，2026-08-12 详细调查后澄清。

## 当前架构：组件直调，非包装器调用

```
conversation_loop.py
    ├── extract_intent()          ← 直接导入，L196-205
    ├── inject_into_system_prompt ← 直接导入，L201-204
    ├── build_act_prefix()        ← 直接导入，L217-226
    ├── enforce_intent()          ← 直接导入，L241-255
    └── EvidenceTracker           ← 直接导入，L676-684 + L4307+

three_layer_loop.py (ThreeLayerLoop 包装器)
    └── execute() → 整合上述全部 + routing + parallel
        └── ⚠️ 未被 conversation_loop.py 调用（有意）
```

## 已接入能力

| 能力 | 来源 | 状态 |
|------|------|------|
| Intent 提取 | `intent_layer.extract_intent` | ✅ 主循环 L196 |
| Intent 注入 | `intent_layer.inject_into_system_prompt` | ✅ 主循环 L201 |
| ACT 前缀 | `loop_engineering.build_act_prefix` | ✅ 主循环 L217 |
| Intent 约束 | `loop_engineering.enforce_intent` | ✅ 主循环 L241 |
| Grounding | `EvidenceTracker.guidance_for_model` | ✅ 主循环 L230 |
| Progress Audit | `EvidenceTracker.audit_structured` | ✅ 主循环 L4823 |
| Tool read/write 记录 | `EvidenceTracker.record_read/write` | ✅ 主循环 L4342-4345 |

## 未接入能力（有意跳过）

| 能力 | 来源 | 原因 |
|------|------|------|
| Skill Routing (`_match_route`) | `three_layer_loop.py:175` | v3 审查：保守决策，避免 phantom skill |
| Parallel classification | `parallel_router.classify_calls` | v3 审查：设计选择，非必须 |
| Parallel safety warning | `parallel_router.can_run_concurrently` | v3 审查：同上 |

## 如何验证模块本身可用

```python
from agent.three_layer_loop import ThreeLayerLoop
loop = ThreeLayerLoop()
r = loop.execute(
    "帮我修bug，调用 terminal 和 write_file",
    tool_calls=[{"function": {"name": "terminal", "arguments": "{\"command\": \"ls\"}"}}]
)
assert r["intent"] == "修一下这个bug，调用 terminal 和 write_file"
assert r["layers"]["routing"]["skill"] == "debug"
assert r["layers"]["execution"]["parallel_safe"] == False
```

## 如需完整三层接入

在 `_build_le_ephemeral_prompt()` (conversation_loop.py:177) 里追加：
1. 调用 `_match_route(intent_text)` → 追加 `[Route] skill=X action=Y`
2. 调用 `classify_calls(tool_names)` + `can_run_concurrently()` → 追加 `[Parallel] safe/NOT safe`

约 15 行改动。

## 相关文件

- `agent/three_layer_loop.py` — 204 行，三层包装器
- `agent/intent_layer.py` — 410 行，意图提取/约束
- `agent/loop_engineering.py` — 174 行，统一适配器
- `agent/evidence_tracker.py` — 545 行，grounding + progress audit
- `agent/parallel_router.py` — 121 行，并行分类
- `agent/_quarantine_hermes-V3-loop-engineering_2026-07-29/` — v3 隔离审查历史
