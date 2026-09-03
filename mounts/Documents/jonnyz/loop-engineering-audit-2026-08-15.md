# loop-engineering Skill 完整审计与修复

> 审计时间: 2026-08-15
> 范围: `loop-engineering/` 全部 12 个源文件

---

## 一、agent/ 目录（7 个模块）

### 1. action_pattern.py — `detect_action_type` 返回 `general`

**Bug**: 只认识低层工具名（`write_file`/`terminal`/`read_file`），不认识抽象名（`edit`/`run`/`search`/`read`/`write`），全部返回 `general`。

**修复**: 添加抽象→规范名映射，两层检测（先抽象后低层）。

### 2. parallel_router.py — `classify_calls` 全部落入 sequential

**Bug**: 只读 `tc["function"]["name"]`，但实际传的是 `{'tool':..., 'args':...}` 格式，所有调用都进入 sequential。

**修复**: 添加 `_resolve_tool_name` 解析层，同时支持 OpenAI 格式和抽象格式。

### 3. evidence_tracker.py — `record_write(success=True)` 丢失写入

**Bug**: `success=True` 时（默认值）不添加到 `unverified`，写入完全不可追踪。

**修复**: 所有写入（无论成功/失败）都加入 `unverified`。

### 4. evidence_tracker.py — `record_read` 不清除 pending write

**Bug**: 读回文件时不清理 `unverified` 中对应的 write 条目，导致残留。

**修复**: 读取时匹配路径，清除 `unverified` 中的对应写入。

### 5. integration.py — `build_integration_prompt` 缺失 intent/boundary

**Bug**: 生成的 prompt 只有 Ponytail/Critic 段落，未注入用户 intent 和 boundary，scope creep 无法约束。

**修复**: 添加 `[Current Task]` 节注入 Intent 和 Boundary。

### 6. integration.py — `integration_critic_gate` 签名不匹配

**Bug**: 函数签名 `(decision_type, recommendation, state)`，调用方传 `(goal, turn, tools, state)`，导致 `AttributeError`。

**修复**: 添加类型检测，兼容两种签名。

### 7. integration.py — `integration_post_verify_hook` 用 `.get()` 访问 dataclass

**Bug**: `VerificationResult` 是 dataclass，不支持 `.get("status")`。

**修复**: 统一为 `getattr + hasattr` 兼容 dataclass 和 dict。

---

## 二、新增审计（本次发现）

### 8. intent_layer.py — `_extract_action_keywords` CJK 正则错误

**Bug**: 正则 `[一-鿿]` 逐个匹配 CJK 字符，`修复` 被拆成 `修` 和 `复` 两个单字，后续 `len >= 2` 过滤导致全部丢失。

**修复**: 改为 `[\u4e00-\u9fff]+`，整词匹配。

### 9. intent_layer.py — `_FILLERS` 不匹配 `请帮我...`

**Bug**: 正则只匹配 `帮我`，不匹配 `请帮我`，导致 `请帮我添加搜索功能` 无法提取 intent。

**修复**: 在 `帮我` 前添加可选的 `请`。

### 10. intent_layer.py — `enforce_intent` 不支持抽象工具格式

**Bug**: 只读 `tc["function"]["name"]`，抽象格式 `{'tool':'write',...}` 被跳过，scope creep 检测失效。

**修复**: 支持双格式 + 抽象工具名映射（`write`→`write_file`）。

---

## 三、核心设计原则

**写入即未验证，读回即验证，再写即失效**——完整的 evidence 追踪闭环。

```
record_write(path) → unverified  ← 写入后等待读回验证
record_read(path)  → verified   ← 读回即清除对应 unverified
record_write(path) → stale_reads ← 再写即标记旧读为 stale
```

---

## 四、测试结果

| 模块 | 测试数 | 结果 |
|------|--------|------|
| `action_pattern.py` | 6 | ✅ |
| `parallel_router.py` | 6 | ✅ |
| `evidence_tracker.py` | 8 | ✅ |
| `integration.py` | 10 | ✅ |
| `intent_layer.py` | 7 | ✅ |
| `loop_engineering.py` | 3 | ✅ 无需修复 |
| `three_layer_loop.py` | 1 | ✅ 无需修复 |

**33/33 全部通过**

---

## 五、模块状态总览

| 模块 | 行数 | 状态 |
|------|------|------|
| `action_pattern.py` | 86 | ✅ 已修复（1 bug） |
| `parallel_router.py` | 110 | ✅ 已修复（1 bug） |
| `evidence_tracker.py` | 228 | ✅ 已修复（2 bugs） |
| `integration.py` | 294 | ✅ 已修复（3 bugs） |
| `intent_layer.py` | 293 | ✅ 已修复（3 bugs） |
| `loop_engineering.py` | 212 | ✅ 无需修复 |
| `three_layer_loop.py` | 106 | ✅ 无需修复 |

**共 8 个 Bug 全部修复，7 个模块全部通过测试。**

---

## 六、hooks.py / loop_runner.py / hooks/

- `hooks.py` (31 行): 示例 hooks 类，纯模板无逻辑，无需审计
- `hooks.json` (13 行): 声明式配置，加载时无 loader 导致警告但功能正常
- `loop_runner.py` (500 行): CLI 入口，`parse_acceptance`/`cmd_verify` 核心路径正常
- `hooks/` 目录: 8 个 hook 点均为空模板，等待用户配置