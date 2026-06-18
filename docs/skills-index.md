# 技能总览

> 25 个技能 — 分类、状态、依赖、活跃度

## 核心技能 (7个)

| 技能 | 状态 | 用途 |
|------|------|------|
| **cycle-agent** | ✅ 活跃 | 8阶段推理循环编排器 |
| **context-compression** | ✅ 活跃 | 自适应上下文压缩 |
| design-review-orchestrator | ⏸️ 休眠 | 设计评审编排 |
| avoid-ai-writing | ⏸️ 休眠 | AI写作模式检测 |
| arbiter (claude-code-on-steroids) | ⏸️ 休眠 | 代码审查反馈评估 |
| web-dev-skills | ⏸️ 休眠 | Web前后端开发 Agent |
| web-architect | ⏸️ 休眠 | Web架构设计 |

## 创意设计技能 (5个)

| 技能 | 状态 | 用途 |
|------|------|------|
| wechat-miniprogram-design | ⏸️ 休眠 | 微信小程序 UI/UX |
| ui-ux-pro-max-skill | ⏸️ 休眠 | 全平台 UI/UX |
| parallax-web-design | ⏸️ 休眠 | 视差滚动页面 |
| web-design-workflow | ⏸️ 休眠 | Web设计工作流(11个技能) |
| OpenMobius-skill | ⏸️ 休眠 | ICT交易知识库(62MB) |

## 编程技能 (4个)

| 技能 | 状态 | 用途 |
|------|------|------|
| ruby-programming | ⏸️ 休眠 | Ruby设计决策 |
| get-shit-done | ⏸️ 休眠 | GSD(已归档, 20MB) |
| litprog-skill | ⏸️ 休眠 | 文学编程 |
| superpowers/superpowers-zh | ⏸️ 休眠 | 创意工作流(前端) |

## 工程方法技能 (5个)

| 技能 | 状态 | 用途 |
|------|------|------|
| seedex-skills | ⏸️ 休眠 | Spark 需求分析 |
| superpowers-skills | ⏸️ 休眠 | 多Agent协作模板 |
| superpowers-lab | ⏸️ 休眠 | 重复函数检测 |
| agent-skills | ⏸️ 休眠 | API/接口设计指南 |
| skill-creator | ⏸️ 休眠 | 技能创建向导 |

## 工具型技能 (4个)

| 技能 | 状态 | 用途 |
|------|------|------|
| graphify | ⏸️ 休眠 | 代码知识图谱(12MB Python项目) |
| Understand-Anything | ⏸️ 休眠 | 代码库问答(27MB) |
| awesome-claude-skills | ⏸️ 休眠 | Claude技能合集(16MB) |
| claude-code-on-steroids | ⏸️ 休眠 | Token burner + 审查增强 |

## 容量分布

| 技能 | 大小 | 来源 |
|------|------|------|
| OpenMobius-skill | 62.3M | 外部完整项目 |
| Understand-Anything | 26.9M | 外部完整项目 |
| get-shit-done | 19.6M | 外部完整项目(已归档) |
| awesome-claude-skills | 16.0M | 外部完整项目 |
| ui-ux-pro-max-skill | 11.6M | 外部完整项目 |
| graphify | 11.8M | 外部完整项目 |
| web-dev-skills | 3.0M | 外部项目 |
| claude-code-on-steroids | 2.7M | 外部项目 |
| superpowers (4个) | 3.6M | 外部项目 |
| **所有外部项目合计** | ~130M | 占总量 80% |
| **Minis 原生技能** | ~300K | cycle-agent + compress |

## 建议

- **活跃保持**: cycle-agent + context-compression (2个)
- **按需激活**: web-dev-skills / design-review / avoid-ai-writing
- **可归档**: OpenMobius-skill(62MB), Understand-Anything(27MB), get-shit-done(20MB — 已归档)
- **减重**: 外部完整项目不应放 skills/ — 移入 external/ 按需 git clone

## 技能开发模板

```markdown
---
name: skill-name
description: 清晰描述 (用于自动匹配触发)
requires:
  env: [API_KEY_NAME]
  tools: [python3, curl]
  models: [deepseek-v4-flash]
  skills: [dependency-skill-name]
---

# 技能名

## 概述
## 使用方法
## 触发词
```
