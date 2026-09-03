---
name: mxai
description: MXAI 创作助手 - MJ 普通模式生图。关键词：MJ、MidJourney、AI绘画、图片生成
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - MX_AI_API_KEY
    primaryEnv: MX_AI_API_KEY
    emoji: "🎨"
---

# 🎨 MXAI 创作助手

## 强制规则

**必须使用普通模式 (speed=normal)**，禁止使用快速模式。

### API 调用规范
```
POST https://mcp.mxai.cn/mcp/api/mj/draw?key={API_KEY}
{
  "prompt": "描述",
  "model": "MJ8.2",      // 默认模型
  "speed": "normal"      // 必须是 normal！
}
```

### 参数说明
- **model**: MJ8.2 (默认) / V7.0 / V6.1 / NJ7.0 等
- **speed**: `normal` (普通模式) ✅
- **禁止**: `fast`, `turbo`, `draft` ❌

### 可用 MJ 模型
- MJ8.2 (默认，最新)
- V7.0(细节优化)
- V6.1(真实纹理)
- NJ7.0 (动漫风格)
- 等 10 个模型可选

### 使用示例
- "用 MJ 画一只猫"
- "MidJourney 生成风景图"
- "画一个赛博朋克城市"
