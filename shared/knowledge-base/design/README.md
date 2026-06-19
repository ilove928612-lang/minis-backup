# 🎨 设计全领域知识库

> 最后更新: 2026-06-19

## 覆盖领域

| 领域 | 文件 | 关键词 |
|------|------|--------|
| UI/UX | `ui-ux.md` | 界面/交互/设计系统/可访问性 |
| 平面设计 | `graphic.md` | 品牌/海报/排版/色彩 |
| 3D设计 | `3d.md` | 建模/材质/灯光/渲染/动画 |
| 动效设计 | `motion.md` | Lottie/Rive/AE/动效系统 |
| 品牌设计 | `brand.md` | VI/Logo/品牌指南/策略 |
| 插画 | `illustration.md` | 风格/角色/场景/商业插画 |
| AI设计 | `ai-design.md` | Midjourney/Stable Diffusion/DALL-E |
| 游戏美术 | `game-art.md` | 概念/UI/场景/角色/特效 |
| 印刷设计 | `print.md` | 工艺/材料/排版/成本 |
| Web设计 | `web-design.md` | 响应式/交互/动效/排版 |

---

## 🎯 设计核心理论

### 设计基础四原则（CRAP）

- **Contrast（对比）**: 通过大小/颜色/粗细创造视觉层次
- **Repetition（重复）**: 一致的元素建立品牌认知
- **Alignment（对齐）**: 视觉元素有秩序地排列
- **Proximity（亲密性）**: 相关元素靠近形成组

### 色彩体系

```
# 色彩心理
🔴 红色 — 激情/危险/能量/食欲
🟠 橙色 — 活力/温暖/创造力
🟡 黄色 — 快乐/乐观/注意
🟢 绿色 — 自然/健康/成长/财富
🔵 蓝色 — 信任/专业/冷静/科技
🟣 紫色 — 奢华/神秘/创意
⚪ 白色 — 简洁/纯净/空间
⚫ 黑色 — 高端/力量/神秘

# 配色工具
- Coolors.co — 快速生成配色方案
- Adobe Color — 色轮规则
- Material Design 3 Color — HCT色彩系统
- Huemint — AI配色
```

### 版式/排版

**字体分类**:
```
衬线体 (Serif) ：  宋体/思源宋/Noto Serif → 传统/高端/文学
无衬线 (Sans) ：   苹方/思源黑/Inter → 现代/简洁/UI
手写体 (Script) ：  静蕾体/Alex Brush → 个性/女性/文艺
展示体 (Display) ：  站酷快乐体 → 标题/海报/短句
等宽体 (Mono) ：   JetBrains Mono → 代码/技术感
```

**排版原则**:
- 正文 16px+ (移动端最小)
- 行高 1.5-1.8x 字号
- 每行 45-75 字符（中文 25-35字）
- 字间距不要用浏览器默认

### 布局体系

**网格系统**:
- 12列网格（Bootstrap/Material）
- 8px 基准单位（material 空间系统）
- 黄金比例 1:1.618
- 斐波那契序列: 8, 13, 21, 34, 55, 89

---

## 🛠️ 工具链

### 设计工具矩阵

| 工具 | 适合 | 平台 | 2026趋势 |
|------|------|------|---------|
| Figma | UI/UX/协作 | Web | AI生成组件/Dev Mode |
| Photoshop | 修图/合成 | Win/Mac | Firefly AI深度集成 |
| Illustrator | 矢量/插画 | Win/Mac | AI描摹增强 |
| Blender | 3D建模/动画 | 全平台 | 4.3+ Geometry Nodes |
| Spline/Rive | 3D UI/动效 | Web | 实时交互原型 |
| Cinema 4D | 动态设计 | Win/Mac | 红移渲染 |
| DaVinci Resolve | 调色/剪辑 | Win/Mac/Linux | Fusion合成 |
| After Effects | 动效/VFX | Win/Mac | 3D空间/动画 |

### AI 设计工具 (2026)

| 工具 | 功能 | 特点 |
|------|------|------|
| Midjourney v7 | 生图/重绘/角色一致 | 审美天花板 |
| DALL-E 3 | 生图 | 文字理解强 |
| Stable Diffusion 3.5 | 本地开源 | 可控性最高 |
| Adobe Firefly | 生成式填充/矢量 | 商业安全 |
| Vizcom | 概念设计→3D | 工业设计 |
| Galileo AI | UI 生成 | 文本→Figma |
| Uizard | 截图→UI | 快速原型 |
| Recraft V3 | 矢量/品牌/插画 | 风格一致 |
| Magnific AI | 图生图放大 | 细节增强 |
| Krea AI | 实时生成 | 实时迭代 |

---

## 🎨 各领域速查

### UI/UX 设计

**设计系统参考**:
- Material Design 3 (Google)
- Human Interface Guidelines (Apple)
- Shadcn/ui (Radix + Tailwind)
- Ant Design (阿里)
- Semi Design (字节)
- Arco Design (字节)

**UX 原则**:
- Fitts定律: 目标越大越近越易点击
- Hick定律: 选项越多决策越慢
- Jakob定律: 用户习惯其他网站模式
- Miller定律: 工作记忆7±2项
- 特斯拉定律: 最少操作路径

**可访问性 (A11y)**:
- WCAG 2.2 AA 标准
- 色彩对比度 4.5:1
- 触摸目标 ≥ 48×48px
- 支持屏幕阅读器 (ARIA)
- 暗色模式适配

### 平面/品牌设计

**品牌系统要素**:
```
Logo (主/次/图标/字标)
   ↓
色彩系统 (主色/辅色/功能色)
   ↓
字体系统 (标题/正文/数字/品牌字体)
   ↓
图形语言 (图标/插画风格/图案/摄影风格)
   ↓
应用规范 (名片/PPT/社交媒体/包装/广告)
```

**包装类型**:
- 极简风 (Apple/Muji)
- 复古风 (Coca-Cola/Polaroid)
- 奢华风 (Chanel/Dior)
- 国潮风 (花西子/故宫文创)
- 环保风 (可回收/素色/牛皮纸)

### 3D 设计

**Blender 核心技能树**:
```
建模 → 雕刻 → UV展开 → 材质 → 灯光 → 渲染
                                      ↓
                                 后期/合成 → 输出
```

**渲染引擎对比**:
| 引擎 | 品质 | 速度 | 适合 |
|------|------|------|------|
| Cycles | ⭐⭐⭐⭐⭐ | ⭐⭐ | 产品/写实 |
| Eevee | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 预览/动效 |
| Redshift | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 商业渲染 |
| Octane | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 高端VFX |
| Unreal | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 实时/游戏 |

### 动效设计

**动效原则**:
1. 缓入缓出 (Ease In Out)
2. 弹性 (Spring)
3. 跟随 + 重叠 (Follow Through)
4. 预备动作 (Anticipation)
5. 夸张 (Exaggeration)
6. 弧线运动 (Arc)
7. 次级动作 (Secondary Action)

**工具选择**:
- Rive: 交互式动效，UI集成
- Lottie: 轻量动效，跨平台
- AE: 复杂动效/VFX
- GSAP: Web动效库
- Framer Motion: React动效

---

## 📐 设计交付标准

### 文件格式

| 用途 | 格式 | 说明 |
|------|------|------|
| 矢量 | SVG/AI/EPS | Logo/图标 |
| 位图 | PNG/WebP | 屏幕使用 |
| 照片 | JPEG | 摄影 |
| 打印 | TIFF/PDF | 印刷 |
| 3D模型 | FBX/glTF/USDZ | 3D交互 |
| 动效 | JSON(Lottie)/.riv | 轻量动效 |
| 原型 | Figma/PDF | 交互演示 |

### 尺寸规范速查

```
社交媒体:
  抖音封面: 1080×1920 (9:16)
  B站封面: 1146×717 (16:10)
  微信封面: 900×383 (2.35:1)
  小红书封面: 1080×1440 (3:4)
  Ins帖子: 1080×1080 (1:1)
  YouTube缩略图: 1280×720 (16:9)
  公众号头图: 900×500 (1.8:1)

屏幕:
  手机: 375/390/393 × 844/852
  平板: 768/834 × 1024/1194
  笔记本: 1440/1512 × 900/982
  桌面: 1920/2560 × 1080/1440

印刷:
  名片: 90×54mm
  A4: 210×297mm
  A3: 297×420mm
  B5: 176×250mm
```
