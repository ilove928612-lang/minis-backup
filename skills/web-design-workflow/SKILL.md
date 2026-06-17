---
name: web-design-workflow
description: "Use for complete web design lifecycle: research → design system → implementation → QA. Covers landing pages, UI components, accessibility, SEO, security review. 11 specialized design skills. Triggers on: 设计网站/landing page/UI设计/网页设计/web design/accessibility/SEO设计"
---

# Web Design Workflow

## 概述
完整的 Web 设计系统，包含 11 个技能文件，覆盖网站从构思到上线的全生命周期。设计为在 Claude Code / Claude.ai 中使用，无需 Figma 或外部设计工具。

## 4 个阶段

### Phase 1 — 研究与策略
- `researching-design-trends.md` — 行业趋势分析
- `critiquing-designs.md` — 结构化设计评审

### Phase 2 — 设计系统
- `building-design-systems.md` — 颜色、字体、间距、设计 Token
- `designing-ui-patterns.md` — 线框图、用户流程、导航

### Phase 3 — 设计实现
- `design-master.md` — 核心设计引擎（前端 + 邮件）
- `translating-design-to-code.md` — 任意设计输入 → 生产级代码
- `image-prompt-formulas.md` — 图片生成提示词公式
- `nanobanana-image-generation.md` — Nanobanana 图片生成

### Phase 4 — 质量保证
- `auditing-accessibility.md` — WCAG 2.2 AA 无障碍审计
- `seo-web-design.md` — Meta 标签、Schema、技术 SEO
- `security-review.md` — 安全审查

## 使用方式

### Claude Code (CLI)
```bash
cp -r skills/* ~/.claude/skills/
```
然后运行：
```
claude "Use the design-master skill to build me a landing page..."
```

### Claude.ai (零配置)
1. 创建 Project
2. 上传 `skills/design-master.md` 到 Project Knowledge
3. 输入你的需求

## 技能清单
| 技能文件 | 描述 |
|---------|------|
| design-master.md | 核心设计引擎 |
| translating-design-to-code.md | 设计→代码转换 |
| building-design-systems.md | 设计系统构建 |
| designing-ui-patterns.md | UI 模式设计 |
| researching-design-trends.md | 趋势研究 |
| critiquing-designs.md | 设计评审 |
| auditing-accessibility.md | 无障碍审计 |
| seo-web-design.md | SEO 设计 |
| security-review.md | 安全审查 |
| image-prompt-formulas.md | 图片提示词 |
| nanobanana-image-generation.md | 图片生成 |
