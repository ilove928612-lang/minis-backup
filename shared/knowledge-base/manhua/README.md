# 🎬 漫剧全流程制作指南

> 最后更新: 2026-06-19

## 什么是漫剧

漫剧 = 漫画+动画+配音。以静态或半动态漫画为基础，配合配音、配乐、音效，生成类动画视频内容。常见于短视频平台（抖音、B站、快手、YouTube Shorts）。

## 核心特点

- **低成本**：不需要逐帧手绘动画
- **高效率**：AI 生图 + 动效 + 配音，单人可完成
- **强故事性**：以漫画分镜叙事为主
- **爆款公式**：强冲突开头 + 反转 + 情感共鸣

---

## 🗺️ 全流程管线

```
剧本 → 分镜 → 角色设计 → 场景/背景 → 画面生成 
  → 人声配音 → 配乐/音效 → 动效合成 → 剪辑成片 → 发布
```

### 阶段 1：剧本（Script）

**格式**: 标题 + logline + 场景列表

```
标题：<故事名>
Logline：一句话梗概
场景列表：
  S01-001 内景 客栈 白天
  李白坐在窗边，面前摆着一块精致的蛋糕...
  S01-002 ...
```

**提示词模板**:
```
写一个XX风格的短剧剧本，时长X秒，核心冲突是XXX。
角色：XXX（性格特征）
世界观：XXX
要求：开头3秒抓眼球，结尾留悬念
```

### 阶段 2：分镜（Storyboard）

每个场景转换为分镜表格：

| 镜号 | 景别 | 画面描述 | 时长 | 台词 | 音效 |
|------|------|----------|------|------|------|
| S01-C01 | 中景 | 李白坐在窗边发呆 | 3s | "今夜的月亮像块饼" | 风声 |
| S01-C02 | 近景 | 蛋糕出现在桌上 | 2s | — | 惊叹音 |
| S01-C03 | 特写 | 李白吃蛋糕落泪 | 4s | "千年没吃过这么甜的东西了" | 情感BGM |

**景别速查**:
- 远景 (Establishing) — 交代环境
- 全景 (Full) — 角色全身+环境
- 中景 (Medium) — 膝盖以上，对话主力
- 近景 (Close-up) — 胸部以上，情绪
- 特写 (Extreme Close-up) — 局部，强调细节

### 阶段 3：角色设计（Character Design）

**角色卡模板**:

```
## 角色名: 李白
- 年龄: 中年
- 服饰: 唐代白色文人长袍，蓝色腰带
- 发型: 束发+文人冠
- 特征: 长须，身形清瘦，眼神忧郁中带狂放
- 表情库: 愉悦🍷/沉思📝/狂放🎭/伤感😢/惊讶😲
- 标志动作: 仰头饮酒/挥笔题诗/抚须微笑
```

**一致性技巧**:
1. 所有画面标注同一个角色参考图
2. 使用 Image-to-Image 或 LoRA 保持一致
3. 同场景尽量一批次生成

### 阶段 4：画面生成（Image Generation）

**推荐模型**:

| 平台 | 模型 | 特点 |
|------|------|------|
| Agnes AI | agnes-image-2.1-flash | 快速出图，写实/插画均可 |
| Midjourney | v6/niji | 品质最高，适合漫剧风格 |
| DALL-E 3 | — | 文字理解强 |
| Stable Diffusion | SDXL | 开源可微调 |

**风格库**:

```
# 古风
A scene in traditional Chinese ink-wash painting style, elegant brushstrokes, scholars and poets, ancient architecture, sweeping landscapes, misty mountains, warm earth tones, soft lighting

# 国潮
Modern Chinese trendy illustration style, bold colors, ink splash elements, urban x traditional fusion, vibrant reds and golds, graphic design aesthetics

# 日漫
Japanese anime style, clean lines, expressive eyes, cel-shaded, dynamic poses, vibrant color palette, Studio Ghibli inspired backgrounds

# 写实电影
Photorealistic cinematic, anamorphic lens, dramatic lighting, film grain, warm color grading, highly detailed textures, shallow depth of field

# 像素风
8-bit pixel art, retro game aesthetic, chunky pixels, limited color palette, nostalgic game boy era

# 暗黑欧美
Dark fantasy, heavy shadows, dramatic contrast, detailed linework, gothic architecture, grim atmosphere, angular character designs
```

### 阶段 5：配音（Voice-over / TTS）

**生成方式**:
1. **AI TTS**（推荐）: Edge TTS / Fish Audio / CosyVoice / GPT-SoVITS
2. **真人录制**：专业配音员，适合长剧
3. **AI 克隆声音**：用样本训练角色专属声线

**角色声线设定**:

| 角色 | 声线类型 | 语速 | 语调 |
|------|---------|------|------|
| 英雄 | 稳重低沉 | 中等 | 坚定 |
| 少女 | 清亮甜美 | 偏快 | 活泼 |
| 反派 | 低沉沙哑 | 偏慢 | 压迫感 |
| 旁白 | 中性磁音 | 中等偏慢 | 叙事感 |
| 搞笑角色 | 变声/夸张 | 快 | 起伏大 |

### 阶段 6：配乐与音效（Music & SFX）

**配乐类型**:
- BGM（背景音乐）: 贯穿始终的情绪基调
- 环境音: 风声、雨声、市井声
- 拟音: 脚步声、开门声、刀剑声
- 转场音: whoosh、升调/降调

**AI 音乐工具**: Suno / Udio / Stable Audio

### 阶段 7：动效合成（Motion & Compositing）

漫剧特有的"半动态"效果:

| 动效类型 | 实现方式 | 适合场景 |
|---------|---------|---------|
| 镜头平移/推拉 | 关键帧缩放+位移 | 场景介绍 |
| 呼吸感 | 画面微缩放(101%) | 静态画面 |
| 角色微动 | 局部区域动画（衣摆、发丝） | 对话场景 |
| 粒子特效 | 花瓣、雪花、光点 | 氛围渲染 |
| 转场 | 淡入淡出/滑入/缩放 | 场景切换 |
| 文字动画 | 打字机效果/弹跳/渐显 | 台词/标题 |

**推荐工具**: CapCut / AE / DaVinci Resolve / 剪映

### 阶段 8：剪辑成片（Editing）

**格式标准**:

| 平台 | 比例 | 时长 | 编码 |
|------|------|------|------|
| 抖音/快手 | 9:16 (竖屏) | 15-60s | H.264 |
| B站 | 16:9 | 1-5min | H.264 |
| YouTube Shorts | 9:16 | 15-60s | H.264 |
| 小红书 | 3:4 / 9:16 | 15-30s | H.264 |

**爆款节奏**:
```
0-3s: 强钩子（冲突/悬念/反转）
3-15s: 展开剧情 
15-45s: 高潮
45-60s: 反转/悬念结尾 + 引导互动
```

---

## 🎯 提示词库（Prompt Library）

### 漫剧场景 Prompt 模板

**古风场景**:
```
Ancient Chinese [environment], Tang Dynasty period, [weather] lighting, 
a [character description] in flowing traditional robes, [action/pose], 
surrounded by [props/decorations], cinematic composition, 
warm ambient light filtering through [windows/trees], 
ink-wash painting color palette, highly detailed, 
atmospheric, emotional
```

**战斗场景**:
```
Dynamic action scene, [character A] and [character B] mid-battle, 
[weapons] clashing, sparks flying, dramatic speed lines, 
[environment] background destroyed by shockwave, manga style, 
impact frames, motion blur, intense expression, 
dramatic upward angle shot
```

**情感场景**:
```
Intimate emotional moment, close-up shot, [character] facing [character], 
tears in eyes, soft [color] lighting, shallow depth of field, 
gentle expression, bitter-sweet atmosphere, 
Chinese ink-wash style background, delicate facial features, 
raw emotion, cinematic
```

### 常用画幅

| 用途 | 尺寸 | 比例 |
|------|------|------|
| 竖屏漫剧 | 1080×1920 | 9:16 |
| 横屏漫剧 | 1920×1080 | 16:9 |
| 封面（方形） | 1080×1080 | 1:1 |
| 封面（竖版） | 1080×1440 | 3:4 |

### 风格化参数库

```
# 视觉风格关键词
style_keywords = {
    "水墨": "Chinese ink-wash painting, brushstrokes, monochrome with subtle colors",
    "工笔": "meticulous Chinese painting, fine lines, detailed brushwork",
    "国潮": "Chinese trend illustration, bold colors, ink splash elements, modern-traditional fusion",
    "日漫": "anime style, cel-shaded, clean lineart, vibrant, expressive eyes",
    "厚涂": "oil painting style, impasto textures, rich brushstrokes, painterly",
    "赛博朋克": "cyberpunk, neon lights, rain-slicked streets, high-tech low-life",
    "蒸汽波": "vaporwave, purple/pink neon, retro 80s synthwave aesthetic, glitch art",
    "水墨赛博": "cyberpunk + ink wash, neon brushstrokes, traditional meets futuristic",
}

# 光照关键词
lighting_keywords = {
    "黄金时刻": "golden hour sunlight, warm amber glow, long shadows",
    "蓝调时刻": "blue hour, twilight, cold blue tones, silhouette",
    "戏剧光": "chiaroscuro, dramatic side lighting, deep shadows, high contrast",
    "柔光": "soft diffused lighting, gentle shadows, dreamy atmosphere",
    "背光": "backlighting, rim light, silhouette edges glowing",
    "烛光": "candlelight, warm amber, flickering shadows, intimate",
}
```

---

## 🛠️ 工具链总表

| 环节 | 推荐工具 |
|------|---------|
| 剧本 | Claude / ChatGPT / 自己写 |
| 分镜 | Storyboarder / 手绘 / AI生成 |
| 角色设计 | Midjourney / DALL-E / SD |
| 背景/场景 | Midjourney / SD XL / Agnes AI |
| 配音 | Edge TTS / CosyVoice / Fish Audio |
| 配乐 | Suno / Udio |
| 音效 | Epidemic Sound / Pixabay |
| 动效 | CapCut / AE / 剪映专业版 |
| 剪辑 | CapCut / Pr / DaVinci / 剪映 |
| 封面 | Canva / PS |
| 发布管理 | 创作者平台 / 定时发布 |

---

## 📊 生产节奏参考

| 类型 | 制作周期 | 人力 | 日更可行性 |
|------|---------|------|-----------|
| 解说型漫剧 | 2-4h/集 | 单人 | ✅ |
| 剧情型漫剧 | 4-8h/集 | 单人 | ⚠️ 隔日 |
| 精良型漫剧 | 1-3天/集 | 2人团队 | ❌ 周更 |
| 系列长篇 | 3-7天/集 | 3人+ | ❌ 周双更 |

---

## 📚 参考资源

- AI 漫剧社群 / 教学
- B站/抖音 漫剧热门榜（每周观察）
- Hugging Face 最新生图/生视频模型
