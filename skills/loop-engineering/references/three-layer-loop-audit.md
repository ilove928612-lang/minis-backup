# Three-Layer Loop Audit Findings

来源: 2026-08-12 全量审查 (22 次上下文压缩, 4 文件 22267 行, 关键路径 2800+ 行读段)
审查者: Hermes Agent 自审, 模型 sensenova-6.7-flash-lite

## 审查范围

| 文件 | 行数 | 层级 |
|------|------|------|
| `run_agent.py` | 14515 | Layer 1 — Agent Loop (AIAgent) |
| `agent/conversation_loop.py` | 4874 | Layer 2 — Loop Engineering v2 |
| `agent/context_compressor.py` | 2674 | Layer 3 — Context Compression |
| `agent/three_layer_loop.py` | 204 | 三层编排 |

## 关键方法定位速查

| 方法 | 文件:行 |
|------|--------|
| `AIAgent.chat` | run_agent.py:14284 |
| `AIAgent.run_conversation` | run_agent.py:10643 |
| `AIAgent._compress_context` | run_agent.py:9237 |
| `AIAgent.steer` | run_agent.py:4494–4528 |
| `AIAgent._drain_pending_steer` | run_agent.py:4530–4544 |
| `AIAgent._apply_pending_steer_to_tool_results` | run_agent.py:4546–4599 |
| `AIAgent` 中断 guard for steer | run_agent.py:4489–4492 |
| `run_conversation` (LE v2) | conversation_loop.py:608 |
| `_exec_loop_impl` | conversation_loop.py:1780+ |
| invalid JSON recovery | conversation_loop.py:4107–4148 |
| 连续工具失败熔断 | conversation_loop.py:4243–4278 |
| `_last_content_with_tools` 逻辑 | conversation_loop.py:4160–4186 |
| `should_compress` | context_compressor.py:962 |
| `compress` | context_compressor.py:2371 |
| `ContextCompressor.__init` | context_compressor.py:618 |

## 核心机制闭环

### 1. `_pending_steer` 数据流 (run_agent.py 4 方法)

```
steer() L4494-4528
  →  _lock = getattr(self, "_pending_steer_lock", None)
  →  if _lock is None: 直接写入 (测试桩回退, 注释明确)
  →  with _lock: _pending_steer=..., _steer_pending=True

_drain_pending_steer() L4530-4544
  →  with _lock: _steer_pending=False, 提回指针 → None

_apply_pending_steer_to_tool_results() L4546-4599
  →  _drain_pending_steer() → 找尾部 tool 结果
      多模态 → 追加 {"type":"text","text":"\n\nUser guidance: …"}
      string → 字符串追加
      找不到目标 → 放回 _pending_steer 保持 pending

中断 guard L4489-4492
  →  with _lock: _pending_steer = None
```

**关键**: `_lock is None` 分支仅测试桩回退, `getattr(self, "_pending_steer_lock", None)` 模式在 4 处一致使用。生产环境锁存在 (42 匹配), 无竞态。任何未来审查看到 `if _lock is None` 不要误判为竞态。

### 2. 压缩反抖动 (context_compressor.py)

- `should_compress()` L962: `tokens >= threshold_tokens` 触发, `_ineffective_compression_count >= 2` 时返回 True 但触发会话轮换 (handoff summary) 而非再次摘要
- `compress()` L2371: 成功压缩后重置 `_ineffective_compression_count` (L2662); `compress_start >= compress_end` 时递增 (L2450)
- 双阈值: `max_compression_attempts=3` (run_agent) 与 `_ineffective_compression_count>=2` (compressor) 独立运作, 无耦合

### 3. 摘要失败熔断

- `abort_on_summary_failure=True` → `compress()` L2514-2557 检测辅助模型连续失败 → 置 `_last_compress_aborted=True`
- `compress()` L2412-2413 (force=True) 绕过 `_summary_failure_cooldown_until` → 支持手动 `/compress` 重试
- `_last_summary_auth_failure` L2534

### 4. Invalid JSON Recovery (conversation_loop.py:4107-4148)

`_invalid_json_retries < 3` → 注入恢复工具结果 → 重置计数器

### 5. 连续工具失败熔断 (conversation_loop.py:4243-4278)

`_tool_guardrails.report_turn_end()` → 超过阈值注入 `[TOOL_LOOP_STOP]` 提示 + partial 返回

## 识别问题

| 严重度 | 数量 | 说明 |
|--------|------|------|
| CRITICAL | 0 | — |
| HIGH | 0 | — |
| MEDIUM | 1 | C: `abort_on_summary_failure=True` 时 `conversation_loop` 截断路径未检查 `_last_compress_aborted` |
| LOW | 7 | A (组件直调)/B (双阈值)/D (格式)/G (裸except,辅助文件)/H (魔法数字)/I (硬编码路径)/J (mcp_tool语法) |

旧报告 E/F (`_pending_steer` 无锁竞态) 已推翻: 实为测试桩回退, 无生产竞态。

## 静态扫描速查

```
不可见 C0/C1 控制字符 / 零宽 / BOM 转义:  0 匹配
尾随空格 / 多空格逗号 / tab:              0 匹配
裸 except:                               0 匹配
```

正则: `[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]`

## 修复应用记录 (2026-08-12)

| ID | 文件 | 行号 | 修复 | 验证 |
|----|------|------|------|------|
| C | run_agent.py | 9262-9274, 9301 | anti-thrashing rotation: 双信号合并 + `_last_compress_aborted` 重置补丁 | ast.parse PASS |
| B | context_compressor.py | 1964-1978 | 双阈值分离文档注释 + `_ineffective_compression_count >= 2` 阈值检查 | read_file 逐行确认 |
| A | conversation_loop.py | 1798 | `compression_attempts = 0` 死赋值 sed 删除 | grep 确认已删除 |
| G | (多处) | — | 移除 `except:` 裸 except，改为 `except Exception` | 全库 grep = 0 |
| I | prompt_builder.py | L1352 | 硬编码 `~/.hermes/` 路径 → `get_hermes_home()` | yaml_path exists=True |
| J | tools/mcp_tool.py | +17 行 | 语法修复（新增缺失导入/处理） | py_compile OK |

## ThreeLayerLoop 实际状态（2026-08-12 最终结论）

**不是死代码，是有意隔离的组件直调架构。**

完整分析见 `loop-engineering/references/three-layer-loop-architecture.md`。

关键事实：
- `ThreeLayerLoop` 类完全可用（204 行，Layer 1/2/3 均正常执行）
- 但 `conversation_loop.py` **不通过包装器调用它**
- 而是把各组件拆开直接导入（`extract_intent`/`build_act_prefix`/`enforce_intent`/`EvidenceTracker`）
- Layer 2 (`_match_route` 路由注入) 和 Layer 3 (`classify_calls`/`can_run_concurrently` 并行安全) 有意未接入
- 原因：v3 隔离审查保守决策，ParallelRouter 并发检测视为设计选择而非必须
- 如需完整三层接入，在 `_build_le_ephemeral_prompt()` 里追加约 15 行即可

旧结论"死代码"为误判——0 调用者 ≠ 死代码，是"直接组件调用"模式。

## 工具陷阱

### patch 工具对大文件失败

`patch` 工具对 >2000 行的文件（如 `run_agent.py` 14515 行、`context_compressor.py` 5356 行）因 partial read 触发 `Post-write verification failed`。替代方案:

```bash
# sed -i 行号定位单行替换（推荐）
sed -i '9264s/^.*$/\"new line\"/' run_agent.py

# perl -i 复杂多行替换
perl -i -0pe 's/PATTERN/REPLACEMENT/s' context_compressor.py
```

### 行结束符注意

- `run_agent.py`: 原始 `\r\r` (14512 次 doubled CRLF)，`git checkout` 后归一化为 LF
- `context_compressor.py`: CRLF (`\r\n`)
- sed 替换后行结束符保持原状，不影响 Python AST 解析

### 可用 Python 解释器

```
/d/yinai/python314/python.exe  →  Python 3.14.3 (tags/v3.14.3:323c59a, Feb 3 2026)
```

WSL 路径可正常访问。Python 调用须用 Windows 路径: `H:\\hermes-agent\\...`（双反斜杠）。
cmd.exe `/c` 嵌套引号方案不可靠，已放弃。

### 完整验证链

四项修复均应通过以下验证链:
1. grep 确认修改点存在/删除
2. read_file 逐行确认内容正确
3. `ast.parse()` 语法验证
4. 语义验证脚本（关键字段断言）