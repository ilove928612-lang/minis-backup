# 🎮 编程 - 游戏开发 (Game Dev)

> 最后更新: 2026-06-19

---

## 🏗️ 游戏开发总览

```
               游戏开发
   ┌─────────────┼─────────────┐
   │             │             │
  引擎         美术           程序
  Unity        2D/3D        逻辑/网络
  Unreal       模型/材质     物理/AI
  Godot        动画/特效     渲染管线
  Cocos        概念/UI       工具/管线
```

## 引擎选型

| 引擎 | 语言 | 2D | 3D | 适合场景 |
|------|------|----|----|---------|
| Unity 7 | C# | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 移动/独立/中大型 |
| Unreal 6 | C++/BP | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | AAA/主机/写实 |
| Godot 5 | GDScript/C# | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 独立/2D/开源 |
| Cocos Creator | TS | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | 小游戏/H5/微信 |

## 2D vs 3D 决策

| 对比 | 2D | 3D |
|------|----|----|
| 开发成本 | 低 | 高 3-5x |
| 美术需求 | 插画师 | 建模+材质+动画师 |
| 性能要求 | 低 | 高 (GPU) |
| 平台适配 | 全平台 | 主机+PC+高端移动 |
| AI生图 | Midjourney/DALL-E直接可用 | 需要3D管线生成 |

## 游戏开发关键领域

```
游戏循环: FixedUpdate → Input → Update → Physics → Render
状态机: Idle → Move → Attack → Hit → Die
碰撞检测: AABB → OBB → 射线 → 碰撞体网格
寻路: A* / NavMesh / Flow Field
网络: Mirror/FishNet(Unity) / GDNative(Godot) / Steamworks
优化: LOD / 遮挡剔除 / 纹理合批 / 对象池
```
