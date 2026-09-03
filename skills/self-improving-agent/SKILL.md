---
name: self-improving-agent
description: "自我改进Agent — 从每次对话中学习，自动优化routing规则和skill选择。记录错误、更新意图匹配、生成skill改进建议。触发: 连续出错/重复错误/需要优化loop/agent learning"
---

# Self-Improving Agent

从每次交互中学习，持续优化三层loop的路由和质量。

## 核心能力

### 1. Error Memory（错误记忆）
- 记录每次 TOOL_BLOCKED / TOOL_FAILED 事件
- 分析失败模式，更新路由规则
- 输出到 /var/minis/shared/improvement_log.jsonl

### 2. Intent Learning（意图学习）
- 监控 classify-intent 的 confidence 分数
- 低置信度案例自动收集，人工审核后更新关键词
- 存储到 /var/minis/shared/learned_intents.json

### 3. Skill Improvement（Skill改进）
- 检测重复的 skill 调用失败
- 生成改进建议写入 team_mutation_log
- 每周自动生成 improvement report

## 使用
```bash
python3 /var/minis/skills/self-improving-agent/learn.py --mode full
```
