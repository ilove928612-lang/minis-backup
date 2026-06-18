# 知识图谱系统

> 轻量语义知识管理

## 设计理念

放弃重型向量数据库，用 **Markdown 双向链接 + 概念覆盖搜索**。
零依赖，Git 可追踪，任何文本编辑器可读写。

## 数据结构

```
knowledge/
├── index.md              # 总索引 — [[concept]] 双向链接
├── concepts/             # 概念节点
│   ├── model-routing.md
│   ├── self-healing.md
│   └── ...
├── patterns/             # 已验证模式 (故障修复等)
│   ├── fix-400-volc.md
│   └── ...
├── decisions/            # 架构决策记录 (ADR)
│   └── 2026-06-17-omni-architecture.md
├── prompts/              # 优化过的提示词模板
│   ├── creative-master-prompts.md  (7大类)
│   └── ...
├── design-templates/     # 设计模板
└── creative/             # 创意产出
    ├── screenplays/
    ├── storyboards/
    └── designs/
```

## 检索机制

### 关键词搜索 (默认)
```
python3 kb-retrieve.py search "火山引擎 400 怎么修"
→ patterns/20260617-火山引擎400修复.md (相关度: 2/2)
→ GLOBAL.md (相关度: 2/0)
→ 2026-06-17.md (相关度: 2/0)
```

### 概念覆盖排序
- 将查询拆为概念词 → 统计每个文档的概念覆盖数
- 高覆盖 + 高关键词匹配 → 优先

## 知识录入

### 自动录入
Phase 8 任务结束时自动调用 `memory_write` 写入决策。

### 手动录入
```bash
python3 kb-retrieve.py add <分类> <标题> <内容>
python3 kb-retrieve.py add patterns "新问题" "根因+修复方案"
```

## 当前知识库

| 类型 | 条目数 | 说明 |
|------|--------|------|
| concepts | 2 | 模型路由矩阵、自愈系统设计 |
| patterns | 2 | 火山引擎400修复、压缩系统重构 |
| decisions | 1 | Omni-Agent架构决策 |
| prompts | 1 (7类) | 创意提示词模板库 |
| **总计** | **6** | |

## 搜索算法

```
Step 1: 关键词匹配 → 计算 score
Step 2: 概念词覆盖 → 计算 concept_match
Step 3: 按 (concept_match, score) 降序排序
Step 4: 返回前 10 条 (记忆加权 +1)
```

### 记忆加权
memory/ 目录下的文件相关度 +1，使近期经验优先展示。

## 升级路径

### 当前 (v1): 关键词 + 概念覆盖
- 优点: 零依赖，快速
- 缺点: 无法理解语义相似性

### 未来 (v2): numpy + cosine similarity
- 用 DeepSeek V4 Flash 生成 embedding
- numpy 计算余弦相似度
- 不影响架构，可渐进切换

## 自学习触发点

| 事件 | 写入内容 | 目标文件 |
|------|---------|---------|
| 修复 Bug | 问题+根因+方案 | patterns/ |
| 架构决策 | 选择+理由+替代 | decisions/ |
| 发现概念 | 定义+关联 | concepts/ |
| 有效提示词 | 模板+结果 | prompts/ |
| 用户偏好 | 习惯+偏好 | memory/GLOBAL.md |
| 每日总结 | 关键发现 | memory/YYYY-MM-DD.md |
