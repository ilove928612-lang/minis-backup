---
name: cycle-agent
description: "Use when the user needs multi-step reasoning, complex problem solving, code review, debugging, optimization, system health checks, or iterative improvement. Triggers on: 审查/审核/调试/优化/重构/压缩/体检/检查/修复/设计架构"
---

# Cycle-Agent — 推理循环编排系统

## 铁律
1. **先写计划** — 复杂任务先列步骤，做完一条勾一条
2. **大拆小** — 大目标拆成独立子任务，按依赖顺序执行
3. **跑通才算完成** — 改完代码必须跑测试或 import 验证，不跑不算完
4. **记下来** — 踩坑记录用 `memory_write` 存，下次不踩同一个

## 流程

```
用户需求 → 列计划(plan.md) → 逐条执行 → 审查(review-bot) → 汇报
                                   ↑ 不通过退回
```

## 使用方法

### 1. 复杂任务：先写计划
```bash
# 写一份 plan.md
file_write path=plan.md content="## 步骤
1. [ ] 分析现有代码结构
2. [ ] 实现功能 A
3. [ ] 实现功能 B
4. [ ] 写测试
5. [ ] 跑通验证"
```

做完一条改一条：
```bash
file_edit path=plan.md old_string="- [ ]" new_string="- [x]"
```

### 2. 大型项目：拆成子任务（走 review-bot 审查）
改完一个模块后：
```bash
python3 /var/minis/skills/_team-tools/review_bot.py <目标文件> -t code --run
```

全部过关再动下一个。

### 3. 踩坑记录
```bash
memory_write content="## 踩坑: <问题描述>\n- 原因: ...\n- 解决: ..."
```

下次碰到同类问题，先 `memory_get` 查历史。

## 工具速查

| 你想做什么 | 用 minis 的什么 |
|---|---|
| 列计划 | `plan_gate.py init/add/done` |
| 改代码 | `file_edit` / `file_write` |
| 运行命令 | `error_recovery.py safe <命令>`（超时保护） |
| 失败重试 | `error_recovery.py retry <命令> --max 3` |
| 查文件 | `file_read` |
| 审查代码 | `review-bot` (审查机器人 skill) |
| 确认全部完成 | `plan_gate.py check`（强制检查） |
| 记踩坑 | `memory_write` |
| 查历史 | `memory_get` |
| 搜知识库 | `python3 /var/minis/shared/knowledge-base/kb.py <关键词>` |
