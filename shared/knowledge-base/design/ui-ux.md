# 🎨 设计 - UI/UX 深度指南

> 最后更新: 2026-06-19

---

## 🧠 用户体验设计核心

### 用户体验五层模型

```
抽象层              具象示例
┌─────────────────────────────────┐
│     战略层 (Strategy)            │ 用户需求 × 产品目标
├─────────────────────────────────┤
│     范围层 (Scope)               │ 功能规格 × 内容需求
├─────────────────────────────────┤
│     结构层 (Structure)           │ 交互设计 × 信息架构
├─────────────────────────────────┤
│     框架层 (Skeleton)           │ 界面布局 × 导航设计 × 信息设计
├─────────────────────────────────┤
│     表现层 (Surface)            │ 视觉设计 × 品牌 × 动效
└─────────────────────────────────┘
```

### 用户研究方法库

```
定性 (Why/How):
  - 用户访谈: 1对1深度对话，5人以上找模式
  - 可用性测试: 观察用户完成任务，发现问题
  - 日记研究: 用户记录日常使用场景
  - 卡片分类: 验证信息架构合理性
  - 焦点小组: 6-8人讨论，探索态度/感受

定量 (What/How Many):
  - A/B测试: 两个版本对比转化率
  - 问卷调查: NPS/CSAT/SUS 量表
  - 分析数据: 点击热图/漏斗/留存
  - 聚类分析: 用户分群/行为模式
```

---

## 📐 设计规范体系

### Material Design 3 (M3)

```
# 核心概念
HCT 色彩系统 (Hue/Chroma/Tone)
Motion 设计语言
Dynamic Color (Material You)

# 色彩角色
Primary — 品牌主色，核心操作
Secondary — 次要操作/强调
Tertiary — 对比色，特殊强调
Error — 错误状态
Surface — 表面色，容器背景
Outline — 描边色，分隔线

# 空间系统
4dp base unit → 8, 12, 16, 24, 32, 40, 48...
Icon: 24dp (触控区域 48dp)
App Bar: 64dp
Bottom Nav: 80dp
Touch target: ≥48×48dp
```

### 组件设计规范

```
# 间距层级
4px — 图标/标签内间距
8px — 相关元素间距（卡片内部）
16px — 同级元素间距（卡片间）
24px — 区块间距
32px+ — 大区块分割

# 字体层级 (M3)
Display Large: 57px / Medium: 45px / Small: 36px
Headline Large: 32px / Medium: 28px / Small: 24px
Title Large: 22px / Medium: 16px / Small: 14px
Body Large: 16px / Medium: 14px / Small: 12px
Label Large: 14px / Medium: 12px / Small: 11px

# 圆角半径
Extra Small: 4px — 按钮/标签
Small: 8px — 输入框/卡片
Medium: 12px — Dialog/Sheet
Large: 16px — 模态卡片
Extra Large: 28px — Bottom Sheet
Full: 50% — 圆形头像
```

---

## 🎯 交互设计原则

### Fitts 定律

```
目标越近越大 → 点击越快
应用:
  - 重要操作放在拇指自然区域 (手机底部)
  - 删除/危险操作放远+小
  - 右上角保留传统习惯位置
```

### 认知负荷最小化

```
# 希克定律: 选择越多，决策越慢
# 雅各布定律: 用户带着其他网站的经验
# 米勒定律: 7±2 个信息组块

设计策略:
✅ 渐进呈现 (Progressive Disclosure)
✅ 分步表单 (Step Wizard)
✅ 默认值 + 智能推荐
✅ 模式识别 (不要重新发明轮子)
✅ 减少短时记忆负担
```

### 操作反馈

```
触发 → 立即反馈 (+ 预期耗时反馈)
↓
操作中 → 进度指示 (loading / skeleton / 过渡动效)
↓
完成 → 结果反馈 (成功/失败提示)
↓
异常 → 错误处理 (明确错误 + 修复引导)
```

---

## 📱 平台设计差异

| 维度 | iOS | Android/Material |
|------|-----|-----------------|
| 导航 | Tab Bar (底部) + Nav Bar (顶部) | Nav Rail (平板) / Bottom Nav |
| 返回 | 左滑手势 | 系统返回键 + 手势 |
| 字体 | SF Pro | Noto Sans / 思源黑体 |
| 动效 | 弹性/自然 | 强调反馈/速度 |
| 弹窗 | Action Sheet (底部) | Bottom Sheet / Dialog |
| 表单 | 内联验证 | 提交后验证 |
| 侧滑 | 编辑/删除 | 更多操作 |

---

## 🧩 常见页面设计模板

### 详情页布局

```
[Header Image / Video]
[标题 + 评分 / 价格]
[操作区: 收藏 / 分享 / 购买]
[Tab: 详情 | 评论 | 推荐]
   └─ 描述
   └─ 参数列表
   └─ 用户评论列表
[推荐 / 相关推荐]
[底部 CTA: 立即购买 / 预约]
```

### 列表/信息流

```
Skeleton 加载 → 实际内容
  ↓
图片(3:2) | 标题
          | 描述（2行截断）
          | 标签 | 时间 | 互动数
  ↓
无限滚动 / 分页加载
下拉刷新
空态/错误态处理
```

### 表单页

```
标题 (明确用途)
  ↓
输入组 (Label + Input + Help Text + Error)
  ┌─────────────┐
  │ 姓名         │
  │ 电话号码     │
  │ 邮箱         │
  │ 密码 (显示/隐藏) │
  ├─────────────┤
  │ 性别: ○男 ○女 │
  │ 生日: [选择器] │
  │ 城市: [下拉]  │
  ├─────────────┤
  │ □ 同意条款   │
  │ [提交按钮]    │
  └─────────────┘
  ↓
成功/失败 Toast
```

---

## 🎨 Figma 工作流

### 组件组织规范

```
📁 项目名/
├── 🎨 01 Design System/
│   ├── Colors (Style)
│   ├── Typography (Style)
│   ├── Spacing / Grid
│   ├── Icons (SVG 组件)
│   └── Components/
│       ├── Button/
│       ├── Input/
│       └── Card/
├── 📱 02 Screens/
│   ├── Home/
│   ├── Detail/
│   └── Settings/
├── 🔄 03 Flows/
│   └── Onboarding.flow
├── 📋 04 Specs/
│   └── Handoff (Dev Mode)
└── 🗂️ 05 Archive/
```

### AI + Figma 插件

```
- Magician — AI生成图标/文案/图片
- Galileo AI — 文本→UI组件
- Wireframe — 草图→组件
- Autoflow — 自动连线
- Stark — 可访问性检查
- Figjam — 白板协作
```
