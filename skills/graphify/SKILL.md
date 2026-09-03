# Graphify

## 概述
Graphify 是一个知识图谱工具，通过 AST 分析为代码库构建知识图谱，帮助 AI 理解和导航大型代码库。由 Graphify Labs 开发，YC S26 批次。

## 功能
- 从代码库构建 AST 知识图谱
- 生成图报告（god nodes + community structure）
- 代码修改后增量更新图谱
- 多语言支持
- 低内存占用

## 使用方式

### 构建知识图谱
```bash
graphify build .
```

### 回答架构问题
先读取图报告获取代码结构概览：
```
# 读取 god nodes 和社区结构
Read: graphify-out/GRAPH_REPORT.md

# 导航 wiki（如果存在）
Read: graphify-out/wiki/index.md
```

### 代码修改后更新图谱
```bash
graphify update .
```
AST-only 更新，无 API 消耗。

## 输出文件
- `graphify-out/GRAPH_REPORT.md` — 图报告（god nodes + 社区结构）
- `graphify-out/wiki/index.md` — 可导航的代码库 wiki

## 注意事项
- 回答架构问题前优先使用图谱而非直接读文件
- 修改代码后运行 `graphify update .` 保持图谱同步
