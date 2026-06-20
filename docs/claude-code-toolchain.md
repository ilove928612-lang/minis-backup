# Claude Code 工具链完全解析

> 从 25 个工具、4 层架构、3 种调度模式看 CC 的工具链设计
> 参考: CC 官方文档 + learn-claude-code s02 深度源码分析

---

## 0. 核心哲学

**Agent = Model (LLM) + Harness (环境)**

工具链是 Harness 的最核心部分 — 给模型"手脚"。CC 的工具链设计准则是：

1. **加一个工具 = 只加一行** — 循环不变，TOOLS + TOOL_HANDLERS 各加一条
2. **模型决定何时用、怎么用** — 代码只执行，不替模型做决策
3. **多而不杂** — 25 个工具，每个只做一件事，做成原子操作

---

## 1. CC 完整工具清单 (25 个)

### 1.1 文件操作工具 (4 个)

| 工具 | 做什么 | 权限? | 特殊行为 |
|---|---|---|---|
| **Read** | 读文件内容 | 否 | 支持行范围；结果不受 maxResultSizeChars 限制（避免无限递归） |
| **Write** | 创建/覆盖文件 | 是 | 大文件自动分块 |
| **Edit** | 精确文本替换（一次一处） | 是 | 只替换第一个匹配；比 Write 更安全 |
| **Glob** | 按模式匹配找文件 | 否 | `**/*.py` 语法 |

### 1.2 Shell 工具 (3 个)

| 工具 | 做什么 | 权限? | 特殊行为 |
|---|---|---|---|
| **Bash** | 执行 shell 命令 | 是 | cd 跨命令持久化（项目目录内）；并发安全检测 |
| **Monitor** | 后台运行命令，实时反馈 | 是 | 每行输出都喂回 LLM，LLM 可实时反应 |
| **PowerShell** | Windows 原生 shell | 是 | 仅 Windows |

### 1.3 代码智能工具 (2 个)

| 工具 | 做什么 | 权限? | 特殊行为 |
|---|---|---|---|
| **Grep** | 文件内容搜索 | 否 | 模式/字符串搜索 |
| **LSP** | 语言服务器协议 | 否 | 跳转定义/查找引用/类型错误/警告 |

### 1.4 子 Agent 工具 (4 个)

| 工具 | 做什么 | 权限? | 特殊行为 |
|---|---|---|---|
| **Agent** | 生成子 Agent，隔离执行 | 否 | 独立 context window；支持 foreground/background 两种模式 |
| **Skill** | 执行 skill（SKILL.md） | 是 | SKILL.md 定义的工作流 |
| **Workflow** | 编排多个子 Agent，返回合并结果 | 是 | 动态脚本编排 N 个子 Agent |
| **SendMessage** | Agent 团队内部通信 | 否 | 异步邮箱模式（团队协作） |

### 1.5 网络工具 (2 个)

| 工具 | 做什么 | 权限? | 特殊行为 |
|---|---|---|---|
| **WebFetch** | 抓取 URL 内容 | 是 | 支持 domain 级别权限控制 |
| **WebSearch** | 网页搜索 | 是 | 需配置搜索引擎 |

### 1.6 任务/调度工具 (9 个)

| 工具 | 做什么 | 权限? |
|---|---|---|
| **TaskCreate** | 创建任务 | 否 |
| **TaskGet** | 获取任务详情 | 否 |
| **TaskList** | 列出所有任务 | 否 |
| **TaskUpdate** | 更新/删除任务 | 否 |
| **TaskStop** | 杀掉后台任务 | 否 |
| **CronCreate** | 创建定时任务 | 否 |
| **CronDelete** | 取消定时任务 | 否 |
| **CronList** | 列出所有定时任务 | 否 |
| **TodoWrite** | 会话 checklist | 否 |

### 1.7 交互工具 (4 个)

| 工具 | 做什么 | 权限? |
|---|---|---|
| **AskUserQuestion** | 向用户问选择题 | 否 |
| **EnterPlanMode** | 进入规划模式 | 否 |
| **ExitPlanMode** | 退出并提交规划 | 是 |
| **EnterWorktree** | 创建/进入 git worktree 隔离 | 否 |
| **ExitWorktree** | 退出 worktree | 否 |

### 1.8 MCP 工具 (3 个)

| 工具 | 做什么 |
|---|---|
| **ListMcpResourcesTool** | 列出 MCP 服务器的资源 |
| **ReadMcpResourceTool** | 读取 MCP 资源 |
| **WaitForMcpServers** | 等待 MCP 连接 |
| **ToolSearch** | 搜索/加载延时工具 |

### 1.9 其他 (2 个)

| 工具 | 做什么 | 权限? |
|---|---|---|
| **Artifact** | 发布 HTML/Markdown 页面 | 是 |
| **PushNotification** | 发送桌面/手机推送 | 否 |

---

## 2. 工具链架构 (4 层)

```
┌──────────────────────────────────────────────────────────────┐
│ Layer 4: 工具验证管线 (5 步)                                  │
│                                                              │
│  Step 1: Zod Schema  → 参数类型/结构检查                      │
│  Step 2: validateInput → 参数值语义检查（路径是否在项目内）    │
│  Step 3: PreToolUse hooks → 钩子可修改/阻止执行               │
│  Step 4: Permission check → allow/ask/deny                   │
│  Step 5: tool.call()  → 实际执行                             │
└──────────────────────────────────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│ Layer 3: 工具调度（分区算法）                                  │
│                                                              │
│  多个 tool_use → 分区为连续的 batch                            │
│  batch 内: 并发安全的一起跑，非安全的单独跑                      │
│  batch 间: 严格顺序                                           │
│                                                              │
│  [Read, Glob, Bash(ls)] Batch1(并发) → [Bash(rm)] Batch2     │
└──────────────────────────────────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│ Layer 2: 工具注册                                            │
│                                                              │
│  TOOLS = [...]           # 告诉模型"我能做什么"                │
│  TOOL_HANDLERS = {...}   # 分发表                             │
└──────────────────────────────────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│ Layer 1: Agent Loop (不变)                                   │
│                                                              │
│  while True:                                                 │
│      response = llm.chat(messages, tools=TOOLS)              │
│      if response.stop_reason != "tool_use": break            │
│      for block in response.content:                          │
│          handler = TOOL_HANDLERS[block.name]                 │
│          output = handler(**block.input)                     │
└──────────────────────────────────────────────────────────────┘
```

---

## 3. 核心机制详解

### 3.1 并发安全检测

CC 的 `isConcurrencySafe(input)` **不是**简单的"只读 vs 写"，而是按具体输入判断：

```
Bash("ls")          → safe  (只读)
Bash("cat file")    → safe  (只读)
Bash("rm file")     → unsafe (写)
Bash("npm install") → unsafe (写)
Read("/path")       → safe
Glob("**/*.py")     → safe
TaskCreate(...)     → safe  (每次都写不同文件)
```

分区算法 (`partitionToolCalls`):

```python
def partition(blocks):
    """按连续块分批，并发安全的合成一批"""
    batches = []
    current = []
    for block in blocks:
        if is_concurrency_safe(block):
            current.append(block)
        else:
            if current:
                batches.append(current)
            batches.append([block])
            current = []
    if current:
        batches.append(current)
    return batches
```

### 3.2 Bash 的 cd 持久化

```
→ Bash("cd src/")    
  cd 跨命令持久化
→ Bash("ls")          # 在 src/ 下执行
→ Bash("cd ..")
→ Bash("pwd")         # 回到项目根
```

限制：
- 只在**项目目录内**持久化
- 跳出项目目录 → 自动重置回根
- **子 Agent 不继承** cd 持久化（每次独立 shell）

### 3.3 工具结果持久化

每个工具有 `maxResultSizeChars`：
- 结果超过阈值 → 落盘文件
- 模型看到的是：`预览(前几行) + 完整内容在 file://path`
- **Read 例外**: `maxResultSizeChars = Infinity`（防止无限递归）

### 3.4 子 Agent (Agent Tool)

```
┌──────────────┐         ┌─────────────────┐
│  Main Agent   │ ─Agent─▶   Subagent       │
│  context      │  tool   │  own context     │
│  lots of ctx  │◀───────│  focused task     │
└──────────────┘         └─────────────────┘
    只看最终结果          看不到中间过程
```

两种模式：
- **Foreground**: 权限提示像主会话一样显示
- **Background**: 不显示权限提示，自动拒绝需要确认的操作

工具隔离：
```
# 只给 3 个工具
agents:
  code-reviewer:
    tools: [Read, Glob, Grep, Bash(ruff:*)]

# 或排除某些工具
agents:
  sandbox-tester:
    disallowedTools: [Write, Edit, Bash(rm:*)]
```

---

## 4. 我们 vs CC 工具链差距分析

| 我们的 | CC 有 | 差距 | 优先级 |
|---|---|---|---|
| Bash ✅ | Bash ✅ | 缺 cd 持久化、并发安全检测 | P1 |
| file_read ✅ | Read ✅ | 缺行范围、结果大小不受限 | P2 |
| file_write ✅ | Write ✅ | 基本一致 | - |
| file_edit ✅ | Edit ✅ | 基本一致 | - |
| ❌ | Glob | 文件模式匹配 | **P0** |
| ❌ | Grep | 内容搜索 | **P0** |
| ❌ | Agent | 子Agent 隔离执行 | **P0** |
| SKILL.md ❌标准 | Skill ✅ | 需加 frontmatter | P1 |
| ❌ | Monitor | 后台命令实时反馈 | P1 |
| ❌ | WebFetch | URL 抓取 | P1 |
| ❌ | WebSearch | 网页搜索 | P1 |
| ❌ | LSP | 代码智能（跳转/引用/类型） | P2 |
| ❌ | AskUserQuestion | 用户澄清 | P2 |
| ❌ | PlanMode | 规划模式 | P2 |
| ❌ | Worktree | Git 隔离工作区 | P2 |
| ❌ | Task System | 任务系统（6 个工具） | **P0** |
| ❌ | Cron | 定时调度 | P1 |
| ❌ | Workflow | 多子Agent 编排 | P2 |
| ❌ | PushNotification | 推送通知 | P3 |
| ❌ | MCP | 300+ 社区工具接入 | **P0** |
| ❌ | 5 步验证管线 | Zod/validateInput/hooks/permission | P1 |
| ❌ | 并发分区调度 | 多工具 batch 并发 | P2 |
| ❌ | 工具权限规则 | allow/ask/deny + pattern | **P0** |

---

## 5. 执行计划 — 按优先级分批实现

### Phase 0 (P0, 现在做): 标准化工具注册 + 权限 + Glob/Grep

```
Week 1:
  □ 工具注册标准化: TOOLS + TOOL_HANDLERS 统一字典
  □ Glob 工具: glob.glob + safe_path
  □ Grep 工具: grep -r 或 Python 搜索
  □ 三级权限: allow/ask/deny + 路径/命令 pattern
  □ MCP 基础集成: 1 个 server (filesystem)

Week 2:
  □ Task 系统: TaskCreate/Get/List/Update/Stop
  □ Agent 工具: 子 Agent 隔离执行 (复用 subprocess)
  □ Skill 标准化: frontmatter + triggers
```

### Phase 1 (P1): 进阶工具

```
  □ Monitor: 后台命令 + 逐行反馈
  □ WebFetch: HTTP 工具
  □ WebSearch: 搜索工具
  □ Bash cd 持久化
  □ Cron 定时任务
```

### Phase 2 (P2): 高级功能

```
  □ 并发分区调度
  □ LSP 代码智能
  □ AskUserQuestion
  □ PlanMode / Worktree
  □ Workflow 多子Agent 编排
```

---

## 6. 核心代码骨架

```python
# ── 工具定义 ───────────────────────────────────────
TOOLS = [
    {
        "name": "glob",
        "description": "Find files by pattern (e.g. **/*.py)",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "glob pattern"}
            },
            "required": ["pattern"]
        }
    },
    {
        "name": "grep",
        "description": "Search for text in files",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string"},
                "path": {"type": "string", "description": "dir or file"},
                "include": {"type": "string", "description": "file glob"}
            },
            "required": ["pattern"]
        }
    },
]

# ── 工具实现 ───────────────────────────────────────
TOOL_HANDLERS = {
    "bash": run_bash,
    "read": run_read,
    "write": run_write,
    "edit": run_edit,
    "glob": run_glob,
    "grep": run_grep,
}

# ── 并发安全 ───────────────────────────────────────
CONCURRENCY_SAFE = {"read", "write", "edit", "glob", "grep"}

def is_safe(tool_name, args):
    if tool_name == "bash":
        return is_read_only_cmd(args.get("command", ""))
    return tool_name in CONCURRENCY_SAFE

# ── 5 步验证 ───────────────────────────────────────
def validate(tool_name, args):
    # 1. schema check (built-in by LLM API)
    # 2. validateInput
    safe_path(args)  # 路径安全
    # 3. PreToolUse hooks
    check_hooks("PreToolUse", tool_name, args)
    # 4. Permission
    check_permission(tool_name, args)
    # 5. execute
    return TOOL_HANDLERS[tool_name](**args)
```
