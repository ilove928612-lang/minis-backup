# 🤖 设计 - AI 设计工具与工作流

> 最后更新: 2026-06-19

---

## 🧠 AI 重塑设计流程

```
传统流程                 AI增强流程
草图 → 精稿 → 渲染     Prompt → 生图 → 精修
原型 → 开发 → 测试     截图 → AI复刻 → 修改
研究 → 产出 → 交付     AI分析 → AI辅助 → 一键交付
```

---

## 🛠️ AI 设计工具矩阵

### 生图工具

| 工具 | 版本 | 特点 | 适合场景 | 费用 |
|------|------|------|---------|------|
| Midjourney | v7 | 审美最高、风格一致 | 概念/插画/品牌 | $10-60/月 |
| DALL-E 3 | — | 文字理解最强 | 复杂提示/排版 | $0.04/图 |
| Adobe Firefly | 最新 | 商业安全、PS集成 | 修图/合成 | 额度制 |
| Stable Diffusion | SDXL/3.5 | 开源可控、本地 | 定制/批量/LoRA | 免费 |
| Flux | Pro/Dev/Schnell | 黑马、真实感强 | 写实/产品 | 免费/付费 |
| Krea AI | — | 实时生成、控制 | 迭代/探索 | $10-30/月 |
| Recraft V3 | — | 矢量+品牌一致 | Logo/插画/品牌 | 免费/付费 |
| Ideogram | — | 文字渲染最强 | Logo/海报/标题 | 免费/付费 |
| Leonardo AI | — | 游戏资产 | 角色/场景 | 免费/付费 |

### 设计辅助工具

| 工具 | 功能 | 输出 |
|------|------|------|
| Galileo AI | 文字描述→UI设计 | Figma 组件 |
| Uizard | 截图→UI/手绘→UI | 可编辑原型 |
| Visily | AI复刻设计 | 可编辑设计稿 |
| Magician (Figma) | 图标/文案/AI填充 | Figma 内 |
| Genius (Figma) | AI设计助手 | 重设计/变体 |
| Pika | 设计稿→交互原型 | 可点击原型 |
| Fontjoy | AI字体配对 | 字体组合 |
| Huemint | AI配色方案 | 色彩系统 |

### 图片处理工具

| 工具 | 功能 |
|------|------|
| Magnific AI | 图生图→放大4-16x/细节增强 |
| Clipdrop | 背景移除/重照明/放大 |
| Remove.bg | 一键去背景 |
| Let's Enhance | 无损放大+修复 |
| Topaz Gigapixel | AI图片放大 (桌面) |
| Runway ML | 视频编辑/绿幕/抹除 |

---

## 🎯 AI 设计工作流

### Logo 设计工作流

```
1. 品牌定位分析 (Claude/ChatGPT 输出关键词)
2. Ideogram 生成多个方向 (含文字渲染)
3. Recraft V3 生成矢量优化版
4. Figma 精调 + 导出 SVG
5. 品牌色生成 (Huemint)
6. 展示场景 (Midjourney 品牌应用图)
```

### UI 设计工作流

```
1. 产品需求 → Claude 生成用户流程 + 信息架构
2. Galileo/Uizard → 草图→初稿
3. Figma 精化 + 设计系统
4. Midjourney → 插图/图标/背景图
5. Magician 生成变体文案/图标
6. Dev Mode 交付开发
```

### 插画/角色设计

```
1. 角色描述 → Midjourney 生成多个角色方案
2. 选定方向 → SD/Firefly 局部调整
3. 一致性训练 → LoRA/Better Face 保持同角色
4. 批量生成 → ComfyUI 工作流
5. 后期 → PS/Figma 合成+调整
```

### AI 生图参数指南

```
# 商业项目
工具: Midjourney v7 / DALL-E 3
参数: --style raw (不美颜) / --s 50-100 (风格化适中)
后缀: "commercial use, clean, professional, high detail"

# 概念/创意
工具: Midjourney v7 / Flux Pro
参数: --stylize 250-500 / --weird 50-200
后缀: "concept art, moody, atmospheric, dramatic lighting"

# 角色设计
工具: Midjourney v7 (niji 6) / Stable Diffusion
参数: --niji 6 (日漫) / --style expressive
后缀: "character design, turn around sheet, clean lineart, white background"

# 产品/写实
工具: Flux Pro / SD 3.5
参数: 高 CFG Scale (7-10)
后缀: "product photography, studio lighting, white background, 8K"

# 印刷/排版
工具: Ideogram / DALL-E 3
提示: 高度详细描述文字内容、字体风格、排版布局
后缀: "typography, vector, clean text, print ready"
```

---

## 💡 AI 生图参数速查

### Midjourney 参数

```
--ar 16:9    — 宽高比 (默认 1:1)
--v 7        — 版本 (默认 v7)
--s 0-1000   — 风格化 (0冷/1000热，默认100)
--w 0-3000   — 怪异度
--c 0-100    — 混乱度 (多样性)
--style raw  — 减少MJ自动美化
--stylize    — s的别名
--no "x,y,z" — 排除元素
--seed 123   — 种子复现
--iw 0.5-2   — 图权重 (垫图时)
--p 0-1      — 个性化
--niji 6     — 日漫风格模型
```

### Stable Diffusion 关键参数

```
CFG Scale: 7 (默认), 3-10 (范围)
  低(3-5): 更自由/艺术感
  高(10+): 更精确/死板
Sampler: DPM++ 2M Karras / Euler a / DDIM
Steps: 20-30 (默认), 40-50 (高质量)
Denoising: 0.3-0.8 (图生图强度)
CLIP Skip: 1-2 (跳过CLIP层)
Hires Fix: 2x缩放 + 0.2-0.4 denoise
```

---

## 🔒 AI 设计版权说明

| 工具 | 商业使用 | 训练数据来源 | 生成物版权 |
|------|---------|------------|-----------|
| Midjourney | 付费版✅ | 互联网训练 | 用户所有 |
| DALL-E 3 | ✅ | 授权+公开 | 用户所有 |
| Adobe Firefly | ✅ | 授权训练 | 用户所有，版权保障 |
| Stable Diffusion | 开源✅ | 公开数据 | 争议中 (LAION) |
| Flux | ✅ | 合成+过滤 | 用户所有 |
| Recraft | 免费版有限 | 自有数据 | 用户所有 |
```
