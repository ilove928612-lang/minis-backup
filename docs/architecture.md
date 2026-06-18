# Omni-Agent 架构设计

> v1.0 | 2026-06-17 | 基于全网搜索 + 6轮对话迭代

## 1. 设计哲学

### 核心原则

1. **能力先行** — 先盘点有什么，再设计怎么用
2. **外取内用** — 全网优秀开源资源按需吸收，不预装不膨胀
3. **自进化** — 每次交互都是学习机会，知识积累形成复利
4. **多模型** — 不同任务自动匹配最优模型，不让一个模型勉强做所有事
5. **可观测** — 一屏看到全局状态，不用问"现在怎么样"

### 借鉴来源

| 来源 | 汲取的能力 |
|------|-----------|
| ARIS (12.2k⭐) | 跨模型对抗审稿、自主研究管线 |
| Ring (197⭐) | 38特化Agent、10门关卡、并行审查 |
| night-market (309⭐) | TDD强制钩子、fix-from-error |
| Lattice (135⭐) | 三阶可组合技能、活上下文层 |
| claude-cybersecurity (151⭐) | 8路并行安全审计 |
| GSD Core | 5步相位环、Spec驱动、子Agent隔离 |
| Claude Code 原生 | Sub-agents/Hooks/Skills/Plugins/Memory |
| Codex CLI | 轻量多模型终端、MCP协议 |

## 2. 四层架构

```
┌─────────────────────────────────────────┐
│ Tier 0: OmniCore (认知-路由-进化)       │
│ 自感知 → 意图路由 → 模型选择 → 进化引擎  │
└─────────────────────────────────────────┘
                    │
    ┌───────────────┼───────────────┬───────────────┐
    ▼               ▼               ▼               ▼
┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐
│🔧工程   │ │🎨设计   │ │🛡️安全  │ │📊数据   │
├─────────┤ ├─────────┤ ├─────────┤ ├─────────┤
│🎬影视   │ │🧠知识   │ │🔬研究   │ │📝文档   │
└─────────┘ └─────────┘ └─────────┘ └─────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│ Tier 2: 技能网 (25个Skill + 5个外部)     │
│ 原子→分子→精炼 / 按需加载 / 自激活       │
└─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│ Tier 3: 知识织体 (Knowledge Graph)      │
│ 概念/模式/决策/提示词 — 双向链接 — 语义搜索│
└─────────────────────────────────────────┘
```

## 3. Tier 0: OmniCore

### 3.1 自感知层

每次启动自动执行 `capability-scanner.py`，建立系统画像：

```json
{
  "models": 10, "skills": 25, "tools": 28,
  "capabilities": {
    "image_gen": true, "video_gen": true,
    "voice": true, "code_exec": true,
    "data_science": true, "browser": true
  }
}
```

### 3.2 意图路由器

分析用户输入 → 映射到能力域：

| 用户说 | 路由到 | 首选模型 |
|--------|--------|---------|
| "帮我写个..." | 🔧 工程 | DeepSeek Reasoner |
| "设计一个 logo/海报/房间" | 🎨 设计 | DeepSeek V4 Pro |
| "审查这段代码" | 🛡️ 安全 | DeepSeek Reasoner |
| "生成一张图" | 🎨 设计 > 生图 | agnes-image-2.1-flash |
| "拍一个视频" | 🎬 影视 | agnes-video-v2.0 |
| "分析数据" | 📊 数据 | DeepSeek V4 Flash |
| "搜索/研究" | 🔬 研究 | DeepSeek V4 Flash |
| "写文档" | 📝 文档 | ark-code-latest |

### 3.3 进化引擎

```
L1 即时学习: 每对话 → 提取偏好/模式/教训
L2 跨会话: 每日 → 合并相似 → 去重 → 分类
L3 自主探索: 空闲 → 扫 GitHub 新技能 → 评估 → 建议
```

## 4. Tier 1: 8 大能力域

### 4.1 🔧 工程域
- **编程**: Python/Shell/Git/Node.js — TDD优先, 增量实现
- **审核**: 8路并行 — 架构/逻辑/安全/测试/性能/死代码/AI痕迹/对抗
- **调试**: fix-from-error → 二分定位 → 回归验证
- **优化**: 性能热点(cProfile)/内存/响应时间

### 4.2 🎨 创意设计域
- **平面设计**: Logo/海报/品牌VI — 提示词从 `creative-master-prompts.md`
- **室内设计**: 户型规划→风格探索→方案生成→渲染出图
- **建筑外观**: 场地分析→体量推敲→立面设计→环境融合
- **UI/UX**: wechat-miniprogram-design/web-architect/parallax-web-design

### 4.3 🛡️ 安全域
- 代码安全审计: OWASP Top 10 / CWE Top 25
- 依赖扫描: 已知漏洞/供应链
- 合规检查: PCI-DSS/GDPR/SOC2
- 外部: claude-cybersecurity (8路并行Agent)

### 4.4 📊 数据域
- 分析: numpy/pandas/scipy
- 可视化: matplotlib (Agg后端)
- ETL: 清洗/转换/管道

### 4.5 🎬 影视创作域
- **剧本**: 梗概→人物→大纲→分场→剧本
- **分镜**: 镜号/景别/机位/描述/时长/声音
- **视频**: agnes-video-v2.0 — num_frames/frame_rate/WxH
- **后期**: 剪辑节奏/转场/配乐建议

### 4.6 🧠 知识域
- 知识图谱: 概念节点 + 双向链接 `[[concept]]`
- 语义搜索: 关键词 + 概念覆盖匹配
- 自学习: 每次交互提取知识 → 写入图谱
- 跨会话: 结构化记忆传递

### 4.7 🔬 研究域
- 全网搜索: browser_use 多引擎
- 文献分析: 结构化提取
- 技术调研: 方案对比矩阵

### 4.8 📝 文档域
- 自动文档: API/README/用户手册
- 变更日志: CHANGELOG 自动生成
- 翻译: 多语言

## 5. 模型路由矩阵

| 任务 | 首选 | 备选 | 理由 |
|------|------|------|------|
| 编程/推理 | DeepSeek Reasoner | V4 Pro | 128K, 深度推理 |
| 设计/创意 | DeepSeek V4 Pro | V4 Flash | 需要创意+结构 |
| 摘要/压缩 | DeepSeek V4 Flash | ark-code-latest | 1M窗口, 便宜 |
| 安全审查 | DeepSeek Reasoner | V4 Pro | 需要严谨性 |
| 快速响应 | ark-code-latest | senseNova | 轻量快速 |
| 知识检索 | DeepSeek V4 Flash | — | 1M容纳大知识库 |
| **生图** | agnes-image-2.1-flash | — | 专用模型, curl直调 |
| **生视频** | agnes-video-v2.0 | — | 异步任务 |

## 6. 技能生命周期

```
注册 → 活跃 → (30天不用) → 休眠 → (90天) → 归档
                                      唤醒 ← 用户触发
```

活跃技能集保持 < 5MB 上下文占用。

## 7. 故障自愈

故障模式库 (`knowledge/patterns/`)：

| 签名 | 症状 | 修复 |
|------|------|------|
| url-truncated | minis-config URL 被截断 | json.dumps(url) 绕过 |
| model-not-in-loop | model_not_found | agentLoopEntries.append |
| missing-apk-pkg | ModuleNotFoundError | apk add py3-xxx |

第 2 次遇到 → 自动修复，不占用往返。

## 8. 文件结构

```
/var/minis/
├── docs/              ← 本套文档
├── knowledge/         ← 知识图谱
│   ├── index.md
│   ├── concepts/ patterns/ decisions/ prompts/ design-templates/
│   └── creative/      (screenplays/storyboards/designs/)
├── skills/
│   └── cycle-agent/
│       ├── SKILL.md   (主编排器)
│       ├── omni-architecture.md (本架构)
│       ├── capability-scanner.py
│       ├── healthcheck.py
│       ├── kb-retrieve.py
│       └── external/  (按需下载)
├── shared/
│   ├── backups/ compression_log.jsonl context_compression_state.json
│   └── cycle-agent/   (激活任务状态)
└── memory/
    ├── GLOBAL.md
    ├── YYYY-MM-DD.md
    └── env_*.sh
```
