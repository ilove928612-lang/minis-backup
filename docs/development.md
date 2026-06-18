# 开发手册

> 技能开发规范、Agent 设计模式、提示词工程

## 技能开发

### 最小 SKILL.md 模板

```markdown
---
name: my-skill           # 唯一标识
description: 清晰描述     # 用于意图匹配
requires:                # 可选，声明依赖
  env: [API_KEY_NAME]
  tools: [python3, curl]
  models: [deepseek-v4-flash]
---

# My Skill

## 概述
一句话说明这个技能做什么。

## 使用场景
列举触发这个技能的具体场景。

## 操作方法
逐步说明如何使用。

## 触发词
- 触发词1
- 触发词2
```

### 质量检查清单

- [ ] `name` 唯一，不与已有冲突
- [ ] `description` 足够清晰让意图路由匹配
- [ ] 有明确的触发词列表
- [ ] 有使用示例
- [ ] 如有依赖，`requires` 字段完整

## Agent 设计模式

### 1. 审查 Agent 模式 (来自 Ring)
```
定义多个特化审查 Agent → 并行执行 → 聚合结果 → 通过/退回
每个 Agent: {role, focus, rubrics, output_format}
```

### 2. 对抗审稿模式 (来自 ARIS)
```
执行Agent → 产出 → 审稿Agent(不同模型) → 批评 → 执行Agent修复 → 循环
关键: 两个模型必须不同，打破自审盲区
```

### 3. TDD 强制模式 (来自 night-market)
```
写测试 → 跑测试(红) → 写代码 → 跑测试(绿) → 重构 → 再跑测试
Hook: 任何"帮我想"请求 → 先检查是否有测试
```

### 4. 管线模式 (来自 Lattice/GSD)
```
Phase1:产出 → Phase2:消费 → Phase3:消费 → ... → Final
每个Phase有Gate，Gate不通过回退
```

### 5. 子Agent委托模式 (来自 Claude Code)
```
主Agent → 分析任务 → 委托子Agent → 子Agent独立执行 → 返回摘要
优点: 子Agent独立上下文，不污染主对话
```

## 提示词工程

### 结构化层次
```
1. 角色: "你是一个资深的 XXX"
2. 任务: 一句话说清要做什么
3. 约束: 格式/字数/风格限制 (定量 > 定性)
4. 示例: 1-2 个期望输出示例 (few-shot)
5. 输出格式: 明确指定格式
```

### 创意设计提示词 (来自 creative-master-prompts.md)
```
# 剧本
"你是资深编剧。根据以下创意生成电影故事梗概:..."

# 室内设计  
"你是室内设计师。为以下需求生成空间方案:..."

# 品牌VI
"你是品牌设计师。为以下品牌设计视觉识别系统:..."

# 安全审查
"你是资深安全工程师。进行全方位安全审计:..."
```

### 禁止模式
- ❌ "请帮我..." — 太模糊
- ❌ "写一个XX" — 没有约束
- ✅ "你是XX角色，任务XX，输出格式YY，控制在NN字以内"

## 测试策略

| 层级 | 测什么 | 工具 |
|------|--------|------|
| 单元 | 每个函数 | Python unittest/pytest |
| 集成 | 模块间交互 | 手动 + 脚本 |
| 契约 | API 输入/输出 | curl + json schema |
| 健康 | 系统可用性 | healthcheck.py |

## 代码规范

### Python
- 类型提示 (Type Hints): 所有公共函数
- 异常处理: `try/except` 带具体异常类型
- 路径: 用 `pathlib.Path` 不用字符串拼接
- 子进程: `subprocess.run(['cmd','arg'], capture_output=True, text=True, timeout=N)`
- matplotlib: 必须 `matplotlib.use('Agg')` 再 import

### Shell
- BusyBox ash (非 bash) — 不用 `**` glob / `{a,b}` / 数组
- 写文件用 `file_write` 不用 heredoc
- 长脚本写文件先再执行

### Git
- .gitignore: 排除 `*.tar.gz` / `skills/*/.git/` / `__pycache__/` / `node_modules/`
- 提交信息: `type: short description` (feat/fix/docs/chore)
