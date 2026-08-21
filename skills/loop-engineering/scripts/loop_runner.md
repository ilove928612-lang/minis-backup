# Loop Engineering — 执行引擎

## 用法
```bash
python3 /var/minis/skills/loop-engineering/scripts/loop_runner.py run acceptance.md --max 10
python3 /var/minis/skills/loop-engineering/scripts/loop_runner.py verify acceptance.md
python3 /var/minis/skills/loop-engineering/scripts/loop_runner.py status
```

## 核心模块
| 模块 | 作用 |
|---|---|
| `agent/loop_engineering.py` | 统一 API 门面 |
| `agent/three_layer_loop.py` | 三层引擎（Intent→Routing→Execution） |
| `agent/intent_layer.py` | 意图提取 |
| `agent/action_pattern.py` | 动作类型检测 |
| `agent/evidence_tracker.py` | 证据追踪/防幻觉 |
| `agent/parallel_router.py` | 并行/串行路由 |
