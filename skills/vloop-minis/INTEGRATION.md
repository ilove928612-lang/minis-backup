# vloop-minis 集成文档

## 架构

```
用户消息 → cycle-agent hooks → UserPromptSubmit handler
                                ↓
                         vloop_check.sh (自动触发检查)
                                ↓
                    如果检测到关键词 → 提示 /vloop run
                                ↓
                    用户运行 /vloop run → 启动循环
                                ↓
                    ┌───────────────────────────────┐
                    │         vloop.sh              │
                    │  (包装 three-style-loop)      │
                    └───────────────────────────────┘
                                ↓
                    ┌───────────────────────────────┐
                    │        Three-Style Loop       │
                    │  L1: Plan → Execute           │
                    │  L2: Judge → Replan           │
                    │  L3: Human Gate               │
                    └───────────────────────────────┘
                                ↓
                    hooks/pre_run → 循环开始
                    hooks/pre_round → 每轮开始
                    hooks/post_round → 每轮结束
                    hooks/post_run → 循环结束
```

## 触发方式

### 1. 手动触发 (推荐)

```bash
/vloop setup    # 配置循环
/vloop run      # 启动循环
/vloop status   # 查看状态
/vloop resume   # 继续 (审核后)
/vloop cancel   # 取消
```

### 2. 自动触发 (可选)

当用户消息包含以下关键词时，系统会提示运行 vloop:

- `vloop`
- `loop run`
- `迭代执行`
- `自动循环`
- `无人值守`
- `three.layer`

触发模式:
- `suggest` (默认): 提示用户运行 `/vloop run`
- `auto`: 自动启动循环
- `disabled`: 禁用自动触发

## Hooks 注册

vloop-minis hooks 可以通过以下方式使用:

### 方式 1: 在 cycle-agent hooks.json 中注册

```json
{
  "UserPromptSubmit": [
    {
      "name": "vloop-check",
      "command": "bash /var/minis/skills/vloop-minis/hooks/vloop_check.sh"
    }
  ]
}
```

### 方式 2: 通过 cordis.patch.yml 注册

已在 `/root/.dsh/profiles/web/cordis.patch.yml` 中配置:

```yaml
- insert:
    - id: vloop-minis
      name: 'vloop-minis'
      path: '/var/minis/skills/vloop-minis'
```

## 状态文件

| 文件 | 说明 |
|------|------|
| `.vloop/loop.json` | 循环配置 |
| `.vloop/state.json` | 运行状态 |
| `.vloop/prd.json` | 产品需求 |
| `.vloop/plan.md` | 任务计划 |
| `.vloop/AWAITING_HUMAN.md` | L3 人类审核 |
| `.vloop/runs/` | 运行日志 |
| `.vloop/.summary.md` | 运行总结 |

## 环境变量

| 变量 | 说明 |
|------|------|
| `VLOOP_DIR` | 状态目录 (默认 `.vloop`) |
| `VLOOP_PROJECT` | 项目名称 |
| `VLOOP_MAX_ITERATIONS` | 最大迭代次数 |
| `VLOOP_EXIT_CODE` | 退出码 |
| `VLOOP_TOTAL_ROUNDS` | 总轮次 |
| `VLOOP_PASSED` | 通过数 |
| `VLOOP_FAILED` | 失败数 |

## 依赖

- `jq` >= 1.6
- `python3` >= 3.8
- `git` >= 2.0
- `bash` >= 3.2
