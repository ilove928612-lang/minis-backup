---
name: loop-engineering
description: "Loop Engineering — 三层意图→路由→执行引擎，含证据追踪与并行路由。在单 Agent 环境提供可验证的迭代循环。触发: loop/迭代/打磨/循环优化/意图提取/证据追踪/动作分类/并行路由"
---

# Loop Engineering

在单 Agent 环境下实现**可验证的迭代循环** + **三层意图路由引擎**。

## 三层架构

```
L1 — Intent  提取用户意图 → 注入 system prompt
L2 — Routing 关键词匹配 → 路由到具体 skill + ACT 操作类型
L3 — Execution 合并 ACT 指导 + 证据追踪 + 并行路由 → 可执行引导
```

## 核心模块

| 模块 | 作用 |
|---|---|
| `intent_layer.py` | 从消息提取意图，中文+英文动词识别 |
| `action_pattern.py` | 检测操作类型（edit_write/run_command/search_find） |
| `evidence_tracker.py` | 追踪每个断言是否有工具验证，防幻觉 |
| `parallel_router.py` | 判断操作并行/串行，优化执行顺序 |
| `loop_engineering.py` | 统一 API 门面 |
| `three_layer_loop.py` | 串联 L1→L2→L3 |

## 使用

```bash
# 运行三层循环
python3 -c "
from agent import three_layer_loop
loop = three_layer_loop.ThreeLayerLoop()
result = loop.execute('帮我修一个 bug')
print(result['layers'])
"

# 单独使用证据追踪
python3 -c "
from agent.evidence_tracker import EvidenceTracker
t = EvidenceTracker()
t.record_read('file_read', '/tmp/x.py', 'code...')
print(t.guidance_for_model())
"

# 运行迭代循环
python3 scripts/loop_runner.py run acceptance.md --max 10
python3 scripts/loop_runner.py verify acceptance.md
python3 scripts/loop_runner.py status
python3 scripts/loop_runner.py reset
```

## Hook 系统（3 种注册方式 × 8 个 Hook 点）

### 8 个 Hook 点

```
pre_run → pre_round → pre_verify → post_verify → on_pass/on_fail → post_round → post_run
```

| Hook 点 | 触发时机 | 参数 |
|---------|---------|------|
| `pre_run` | 整个循环开始前 | total_items, max_rounds |
| `pre_round` | 每轮开始前 | round_n, max_rounds, passed, failed, total |
| `pre_verify` | 验证单项前 | item, round_n |
| `post_verify` | 验证单项后 | item, result, round_n |
| `on_pass` | 单项通过时 | item, result, round_n |
| `on_fail` | 单项失败时 | item, result, round_n |
| `post_round` | 每轮结束后 | round_n, max_rounds, passed, failed, total, all_pass |
| `post_run` | 整个循环结束后 | total_rounds, max_rounds, all_pass, passed, failed |

### 注册方式

| 方式 | 文件 | 特点 |
|------|------|------|
| JSON 声明式 | `hooks.json` | 最轻量，每个 hook 一行 shell 命令，支持 `$变量` 插值 |
| Python 类 | `hooks.py` | 最灵活，实现 `LoopHooks` 类，自动匹配参数 |
| Shell 脚本 | `hooks/*.sh` | git-hooks 风格，环境变量传递，`hooks install` 一键生成骨架 |

### CLI 参数

| 参数 | 作用 |
|------|------|
| `--hooks <path>` | 指定 hooks.json 或 hooks.py 路径 |
| `--no-hooks` | 禁用所有 hooks |
| `LOOP_HOOKS_DIR=<path>` | 环境变量指定 hooks 目录 |

详细文档见 `HOOKS.md`。

## 导入方式
```python
# 正确：从 loop-engineering/ 目录作为包导入
import sys; sys.path.insert(0, "/var/minis/skills/loop-engineering")
from agent.loop_engineering import LoopEngineering
from agent.three_layer_loop import ThreeLayerLoop
```


## 与 Gauntlet Loop 的区别

| | Gauntlet Loop | Loop Engineering |
|---|---|---|
| 环境 | 需多 Agent subagent | 单 Agent 即可 |
| 验证 | 独立 Critic 主观评审 | 证据追踪 + 客观断言 |
| 附加 | — | 意图提取 / 并行路由 / 死循环检测 |

## Minis Auto-Trigger

**已实现自动触发**：每次收到用户消息后，AI agent 手动调用 `route-intent` CLI 进行关键词匹配。

### 触发流程

```
用户发消息 → AI agent 执行:
  echo '{"message": "<用户消息>"}' | python3 \
    /var/minis/skills/loop-engineering/hooks/python/hooks.py route-intent
→ 输出 {"ok": true, "matched": bool, "skill": str|null, "action": str|null}
→ matched=true 时，将 skill+action 纳入处理决策
```

### 快捷调用

```bash
# 完整结果
echo '{"message": "帮我迭代打磨代码"}' | python3 /var/minis/skills/loop-engineering/hooks/python/hooks.py route-intent

# 简版（仅 skill 名）
python3 /var/minis/skills/loop-engineering/auto_trigger.py quick-check "帮我迭代打磨代码"
```

### 路由覆盖关键词

| 路由 | 触发关键词 |
|------|-----------|
| loop-engineering | loop, 迭代, 打磨, gauntlet, 循环, replan, 重新规划, 完善, 改进, 修正, 修补 |
| install | install, 安装, 装上, 拉取, clone |
| debug | fix, bug, error, 报错, 异常, 崩溃, 段错误, 修复, 修好, 改正, debug, 调试, 诊断, 排查, 定位, trace, 堆栈 |
| build | build, compile, 构建, 编译, 打包 |
| deploy | deploy, deploying, 部署, 上线, 发布, release, publish |
| security | security, 安全, audit, 审计, 漏洞, 泄露, sensitive |
| test | test, 测试, 跑测试, 单测, 集成测试 |
| search | search, 查找, 搜索, 搜, 找, find |
| review | analyze, 分析, review, 审查, 审核, check, 检查 |
| write | write, 写, 生成, 创建, 新建, 实现, implement, 搞, 弄, 做, 开发 |
| update | update, 更新, 升级, upgrade, patch |
| optimize | optimize, 优化, improve, 改善, better, 加速, 提速 |
| refactor | refactor, 重构, 重构成, 拆成 |
| edit | edit, 修改, 改动, 变更, 改, 调整 |
| read | 看, 看看, 查看, 读, 阅读, 显示, show, 看一, 看下 |
| delete | delete, 删除, 移除, remove, rmdir, rm |
| move | move, 移动, 重命名, rename, mv, 剪切 |
| copy | copy, 复制, cp, 拷贝 |
| diff | diff, 比较, 对比, 差异, 差别 |
| config | config, 配置, 设置, settings, configure, 环境配置 |
| document | document, 文档, docs, 说明, 说明文档 |
| compress | compress, 压缩, 收敛, 摘要, 总结, 提炼 |
| run | 启动, 开始, 跑, 运行, 执行, 打开, 打开界面 |
| frontend-design | 复刻, 一比一, 还原, 仿制, 重制, 像素级, ui, UI, 界面, 原型, replicate, pixel |

### 文件布局

```
skills/loop-engineering/
├── hooks.json              # loop_runner 的扁平 hook 注册（8 个 hook 点）
├── hooks/
│   ├── hooks.json          # Minis 事件 hook 注册（嵌套结构，当前未加载）
│   ├── scripts/
│   │   ├── _common.js      # 共享工具（输入解析、emit、stripHookEcho）
│   │   ├── on_user_prompt.js   # UserPromptSubmit 入口（Node）
│   │   ├── on_pre_tool.js      # PreToolUse 入口（Node）
│   │   └── on_post_tool.js     # PostToolUse 入口（Node）
│   └── python/
│       └── hooks.py        # Python CLI（意图提取、证据追踪、路由匹配）
└── scripts/
    └── loop_runner.py      # BUILD→VERIFY→EVALUATE 迭代引擎
```

### 缓存

- 路径: `${TMPDIR}/loop-engineering/intent.json`（或 `/data/user/0/com.openminis.app/cache/loop-engineering/`）
- 内容: `{intent, boundary, turn_count, updated_at}`
- 每轮 `extract-intent` 自动更新

### Minis 手动触发（替代 hook）

由于 Minis app 的 plugin 分发层未接 `UserPromptSubmit`，需在每轮对话中手动调用：

```bash
python3 /var/minis/workspace/loop-trigger.py "你的消息"
```

输出示例：
```
[Risk Tier] 1 (标准风险 — 建议标准闭环：执行 → 验证 → 确认)
[Intent Type] optimize tags=[optimization]
[Confidence] 0.4
[Intent] 优化这个代码的性能
[Route] skill=optimize action=edit_write keywords=('optimize', '优化', ...)
[Parallel] safe
```

### 注入格式

UserPromptSubmit 输出到 `additionalContext`:
```
[Current Task]
# Intent: <提取的意图>
# Boundary: <边界描述或 none>
```

PreToolUse 输出到 `additionalContext`:
```
[Evidence] 本轮已追踪 N 个文件操作:
- 写 /path/to/file (file_write)
- 读 /path/to/file (read)
```

---

## Minis 集成（已完成 2026-08-20）

### 自动触发方式

#### 1. Minis Agent (cycle-agent)
- **位置**: `/var/minis/skills/cycle-agent/hooks/handlers/userpromptsubmit.py`
- **触发**: 每次用户发送消息时自动运行
- **流程**: 敏感信息过滤 → 三层循环分类 → 输出 guidance

#### 2. DSH Web (cordis 插件)
- **位置**: `/root/.dsh/profiles/web/plugins/loop-engineering/`
- **触发**: 用户发送消息时 cordis guard 自动注入
- **状态**: 源码已创建，需要 DSH web 重启加载

#### 3. 手动触发
```bash
python3 /var/minis/workspace/loop-trigger.py "消息内容"
```

### 缓存持久化
- **位置**: `/data/user/0/com.openminis.app/cache/loop-engineering/`
- **文件**: `intent.json`, `evidence.json`, `audit.log`
- **历史**: 120+ turns 已记录

### 输出格式
```
[Three-Layer Loop]
[Risk Tier] 1 (标准风险 — 建议标准闭环：执行 → 验证 → 确认)
[Intent Type] optimize tags=[optimization]
[Confidence] 0.4
[Intent] 优化代码性能
[Route] skill=optimize action=edit_write keywords=('optimize', '优化', ...)
[Parallel] safe
```
