# 🎯 提示词库（Prompt Library）

> 最后更新: 2026-06-19
> 按领域分类，可直接复制使用

## 📖 目录

1. [AI 生图 Prompt](#-ai-生图-prompt)
2. [AI 视频 Prompt](#-ai-视频-prompt)
3. [AI 音乐 Prompt](#-ai-音乐-prompt)
4. [编程/代码 Prompt](#-编程代码-prompt)
5. [写作/内容 Prompt](#-写作内容-prompt)
6. [设计 Prompt](#-设计-prompt)
7. [角色/人物 Prompt](#-角色人物-prompt)
8. [风格混合 Prompt 库](#-风格混合-prompt-库)
9. [Prompt 工程技巧](#-prompt-工程技巧)

---

## 🎨 AI 生图 Prompt

### 基础公式

```
[主体/场景] + [动作/状态] + [环境/背景] + [光照] + [风格] + [构图] + [细节]
```

**示例**: `一位唐代诗人在古木桌旁吃蛋糕，神情愉悦，古色古香的房间，黄金时刻暖光，写实电影风格，中景特写，细节丰富`

### 人物 Prompt 模板

```
# 写实人物
Photorealistic portrait of [描述], highly detailed skin texture, 
natural lighting, [镜头焦段]mm lens, shallow depth of field, 
candid expression, [服装描述], [背景描述], 
professional photography, 8K, soft color grading

# 动漫人物
Anime character design of [描述], [发型/瞳色/表情], 
wearing [服装], dynamic pose, clean lineart, cel-shaded,
vibrant [主色调] color palette, simple background, 
full body shot, character sheet style

# 古风人物
Traditional Chinese painting style, [朝代] dynasty [角色类型], 
flowing silk robes in [颜色], [动作/姿态], 
[环境] setting, ink-wash painting aesthetic, 
elegant brushstrokes, subtle color palette, 
ancient Chinese atmosphere
```

### 场景 Prompt 模板

```
# 室内
Interior of [空间类型], [时代/风格] architecture,
[家具/装饰], natural light streaming through [窗户类型],
warm ambient atmosphere, [时间] mood,
cinematic composition, depth, texture

# 室外
[环境类型] landscape, [天气] weather, [时间] lighting,
wide establishing shot, atmospheric perspective,
[季节] colors, dramatic sky, natural elements,
breathtaking view, photorealistic

# 幻想
Epic fantasy [场景], floating [元素], magical [光线],
ethereal atmosphere, glowing [颜色] particles,
otherworldly landscape, surreal scale,
dramatic composition, cinematic lighting
```

### 中式/国风场景模板

```
# 古建筑
Ancient Chinese [建筑类型], flying eaves, dougong brackets,
vermillion pillars, green-glazed roof tiles, stone lion guardians,
arched bridges over lotus pond, ink-brush pine trees in mist,
traditional garden landscape, Ming Dynasty architectural style,
golden hour light, atmospheric mist

# 山水画意境
Chinese ink-wash landscape, layered mountains fading into mist,
waterfall cascading through clouds, scholar in a tiny boat,
pavilion on cliff edge, pine trees clinging to rocks,
monochrome with subtle indigo wash, blank space (留白),
poetic composition, Song Dynasty painting style

# 市井生活
Bustling ancient Chinese street, Song Dynasty marketplace,
lanterns hanging across the street, food stalls steam rising,
merchants in traditional clothing, children playing,
wooden shophouses with upturned eaves, warm golden atmosphere,
busy but harmonious, cinematic documentary style
```

---

## 🎬 AI 视频 Prompt

### 基础视频公式

```
[场景描述], all elements in motion: [关键动画元素细节],
camera movement: [推拉摇移跟], lighting: [光照变化],
atmosphere: [氛围描述], duration/pace: [节奏],
cinematic, slow motion, [风格]
```

### 漫剧动效 Prompt

```
# 微动效 (毛刺/呼吸感)
A static scene with subtle animation: [主体] gently moving,
[元素1] swaying in breeze, [元素2] flickering,
[元素3] gently floating, soft motion, dreamy atmosphere,
gentle and subtle, cinematic loop

# 镜头推拉
Cinematic dolly zoom on [主体], 
[动作] happening, camera slowly pushing in,
focus shifting from [A] to [B],
dramatic tension building, 24fps film look

# 粒子/特效
Atmospheric particles: [花瓣/雪花/萤火虫/光点] softly falling,
[主体] in the midst of particles, slow motion,
dreamy and magical atmosphere, soft glowing lights,
ethereal, cinematic
```

### 场景转换 Prompt

```
# 季节交替
Time-lapse transition of [场景] through four seasons,
spring blossoms → summer green → autumn gold → winter snow,
smooth morphing transition, dreamy speed, 
magical atmosphere, cinematic

# 日夜转换
Sunset to night transition of [场景],
sky shifting from warm orange to deep blue,
stars appearing one by one, lights turning on,
smooth time-lapse, cinematic golden hour
```

---

## 🎵 AI 音乐 Prompt

### 音乐生成公式 (Suno/Udio)

```
[流派], [风格描述], [情绪], [节奏/BPM],
[乐器], [人声类型], [结构]
```

**示例**:
```
# 古风配乐
Traditional Chinese instrumental, guzheng and dizi melody,
peaceful and melancholic, slow tempo, 60 BPM,
flowing water sounds in background, ancient forest atmosphere,
no vocals, instrumental, cinematic orchestration

# 情感BGM
Emotional piano piece, soft strings build up,
bittersweet and hopeful, mid-tempo,
minimal at start, crescendo at climax,
instrumental, cinematic, emotional journey

# 战斗BGM
Epic orchestral battle music, taiko drums, brass,
intense and powerful, fast tempo 140 BPM,
explosive percussion, dramatic string section,
full orchestra, heroic crescendo, trailer music style

# 轻松日常
Lo-fi hip hop, gentle guitar loop, subtle vinyl crackle,
warm and cozy, chill tempo 75 BPM,
simple melody, relaxed beat, study/relax vibe,
no vocals, instrumental loop
```

---

## 💻 编程/代码 Prompt

### 代码生成模板

```
# 功能实现
请用 [语言] 实现 [功能描述]。
要求：
- 输入：[输入格式]
- 输出：[输出格式]
- 性能要求：[时间复杂度/内存限制]
- 边界情况：[特殊输入处理]
- 错误处理：[异常处理方式]
- 代码风格：[PEP8/Google Style/etc]

# 代码审查
请审查以下代码：
[代码]
关注点：
1. 安全漏洞（特别检查 SQL注入/XSS/权限校验）
2. 性能瓶颈
3. 可维护性
4. 错误处理
5. 测试覆盖
输出格式：问题级别(严重/主要/次要) + 行号 + 原因 + 修复建议

# 架构设计
请为 [项目描述] 设计系统架构。
需求：
- 功能：[列表]
- 非功能：[性能/可用性/扩展性]
- 技术栈偏好：[可选]
输出：
1. 架构图（文字描述）
2. 模块划分
3. 数据流
4. 技术选型理由
5. 可选的替代方案
```

---

## ✍️ 写作/内容 Prompt

### 短视频脚本

```
请写一个 [时长] 的 [平台] 短视频脚本。
主题：[主题]
目标人群：[人群描述]
核心钩子：[前3秒吸引点]
风格：[搞笑/感动/科普/悬疑]
结构：
0-3s: 钩子
3-15s: 展开
15-30s: 高潮
30-45s: 结尾+引导
```

### 文案/标题

```
# 爆款标题公式
- 数字法: "3个你绝对不知道的..."
- 反差法: "月薪3000和月薪30000的差别..."
- 痛点法: "如果你也[痛点]，一定要..."
- 悬念法: "为什么[现象]？答案藏在这里"
- 权威法: "[大咖]说：..."

# 小红书文案模板
标题：[吸引眼球的标题]
正文：
  - 开头：共鸣/痛点/好奇心
  - 中间：干货步骤/测评细节/对比
  - 结尾：总结+互动引导+标签
标签：#[核心词] #[场景] #[人群]
```

---

## 🎨 风格混合 Prompt 库

### 经典混合风格

```
# 水墨赛博朋克
Cyberpunk city in traditional Chinese ink-wash painting style,
neon lights painted with ink brushstrokes, 
floating lanterns instead of holograms,
East-meets-West dystopian aesthetic,
contradiction of ancient and futuristic,
misty rain in pixelated calligraphy,
high contrast black ink with electric cyan and magenta

# 浮世绘科幻
Japanese ukiyo-e woodblock print meets sci-fi,
Hokusai style wave with robotic ships,
traditional kimono with cybernetic enhancements,
bold outlines, flat colors, woodgrain texture,
techno-orientalist aesthetic, retro-futurism

# 洛可可赛博
Rococo x Cyberpunk fusion, ornate golden filigree
on cybernetic implants, flowing silks with circuit patterns,
pastel pink and cyan neon in Versailles-like architecture,
18th century aristocratic fashion meets future,
extravagant and decadent, high detail

# 像素国风
Chinese ink wash painting rendered in pixel art,
8-bit palette with traditional Chinese colors,
retro game aesthetic with classical composition,
rice terraces and mountains in pixelated form,
nostalgic meets timeless, low-res high-art
```

---

## 💡 Prompt 工程技巧

### 通用原则

1. **具体 > 抽象**: "穿白色唐代长袍的中年男子" 好于 "一个古人"
2. **负向提示同样重要**: "no text, no watermark, no blurry, no deformed hands"
3. **权重调整**: 用 `(关键词:1.2)` `[关键词:0.8]` 控制权重
4. **分层描述**: 主体→环境→光照→风格→画幅 逐层展开
5. **参考艺术家**: "in the style of 吴冠中 / 宫崎骏 / Syd Mead"
6. **种子复现**: 记录好图种子号，迭代微调

### 进阶技巧

```
# 角色一致性
Use image-to-image with character reference images,
maintain same facial features, clothing, and proportions,
keep character description identical in every prompt,
batch generate all scenes for same character

# 场景一致性
Same location described consistently,
same lighting conditions for same time of day,
same color palette throughout the series,
reference environment concept sheets

# 连续叙事一致性
Character positioning consistent across frames,
continuity of props and clothing,
consistent camera language,
maintain visual flow between scenes
```
