# Omni-Agent 知识图谱总索引
> 自进化智能体知识库 — 实际文件清单（不含画饼条目）
> 最后更新: 2026-06-17

## Concepts (概念)
- [[20260617-模型路由矩阵]] — 各模型擅长任务的对照表
- [[20260617-自愈系统设计]] — healthcheck + 故障模式库设计

## Patterns (模式 / 已验证修复)
- [[20260617-火山引擎400修复]] — minis-config URL 截断 + agentLoopEntries 注册
- [[20260617-压缩系统重构]] — 多模型回退链 + 压缩等级自适应

## Decisions (决策记录)
- [[20260617-omni-agent架构决策]] — Tier 0-3 四层架构选型理由

## Prompts (提示词模板)
- `prompts/creative-master-prompts.md` — 7 大类创意任务提示词
- `prompts/security-audit.md` — 安全审计模板
- `prompts/data-analysis.md` — 数据分析模板
- `prompts/creative-design.md` — 创意设计模板
- `prompts/film-creation.md` — 影视创作模板
- `prompts/research.md` — 研究调研模板
- `prompts/documentation.md` — 文档生成模板
- `prompts/DOMAIN-INDEX.json` — 能力域模板索引

## 统计
- 实际条目: 6 (concepts 2 + patterns 2 + decisions 1 + prompts 1)
- 待补: 设计模板 / 安全审计提示词 / 各能力域专用模板（按需创建，不预占目录）

## 录入方式
```bash
python3 /var/minis/skills/cycle-agent/kb-retrieve.py add <category> <title> <content>
python3 /var/minis/skills/cycle-agent/kb-retrieve.py search <关键词>
```
