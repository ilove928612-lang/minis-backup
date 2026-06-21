---
name: team-dashboard
description: "团队引擎仪表盘 — 查看任务状态、Worker 统计、写入审计。触发: dashboard/面板/统计/数据看板"
---

# 团队仪表盘

## 生成数据面板
```bash
python3 /var/minis/skills/cycle-agent/gen_dashboard.py
```
生成后打开 [📊 面板](minis://workspace/dashboard.html) 查看。

## 面板内容
- 任务数量统计（待办/执行/审核/重做/完成/失败）
- Worker 状态（LLM 调用次数、工具调用、状态）
- 任务列表（含角色、类型、分配）
- 写入审计记录（谁在何时改了哪个文件）
- 最近报告列表

## 数据来源
- `.team/tasks/*.json` — 任务数据
- `.team/stats/current.json` — Worker 统计
- `.team/mutation_log.json` — 写入审计
- `.team/reports/` 和 `.team/audits/` — 报告
