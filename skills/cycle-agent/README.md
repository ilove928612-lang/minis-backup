# Omni-Agent

> Minis 本地的全能智能体工作台 — 19 个命令 / 27 个 MCP 工具 / 6 大能力域

```bash
# 一句话：直接说需求
omni "画一只可爱的猫 --style ghibli"
omni "项目完成的怎么样"
omni "体检一下"

# 或者跑命令
omni gen-image "赛博朋克城市" --count 3 --style cyberpunk
omni projects --stats
```

---

## 全局安装

```bash
cat > /usr/local/bin/omni << 'SH'
#!/bin/sh
exec python3 /var/minis/skills/cycle-agent/omni.py "$@"
SH
chmod +x /usr/local/bin/omni

# 之后直接用
omni status
```

---

## 命令总览 (19 个)

### 🎨 生图/视频

```bash
gen-image <prompt> [选项]         # 一键生图
gen-video <prompt> [选项]         # 生成短视频
generate <项目目录> [方向]         # 项目内出图/视频
```

**gen-image 完整选项 (25 项):**

| 参数 | 说明 | 示例 |
|---|---|---|
| `--style NAME` | 14 种风格预设 | `--style ghibli` |
| `--count N` | 多张变体 (1-6) | `--count 3` |
| `--size WxH` | 自定义尺寸 | `--size 1920x1080` |
| `--aspect W:H` | 快捷宽高比 | `--aspect 16:9` |
| `--quality HD` | 画质 | `--quality hd` |
| `--seed N` | 固定随机种子 | `--seed 42` |
| `--steps N` | 采样步数 (1-100) | `--steps 30` |
| `--cfg-scale F` | 引导强度 (1-30) | `--cfg-scale 7.5` |
| `--enhance` | 扩写/优化 prompt | `--enhance` |
| `--no-enhance` | 跳过扩写 | `--no-enhance` |
| `--negative NEG` | 反提示词 | `--negative "ugly"` |
| `--model NAME` | 生图模型 | `--model agnes-image-2.1-flash` |
| `--from-file <路径>` | 文件批量生图 | `--from-file prompts.txt` |
| `--process <路径>` | 本地处理(零API) | `--process img.png resize 800 600` |
| `--select N` | 取项目第 N 个 prompt | `--select 2` |
| `--project <目录>` | 同步到项目 | `--project 产品海报设计` |
| `--save <目录>` | --project 简写 | `--save 产品海报设计` |
| `--dry-run` | 只看 prompt 不调 API | `--dry-run` |
| `--list-styles` | 查看所有风格 | `--list-styles` |

**gen-video 选项:** `--count N / --duration S / --frames N / --fps N / --size WxH / --aspect W:H / --model NAME / --project <目录> / --enhance / --from-file <路径> / --dry-run`

### 📋 项目工作区

```bash
route <需求>           # 路由到合适的 Phase + 能力域
run <需求>             # 生成执行计划
scaffold <域> <项目名>   # 创建工作区 (data/security/creative/film/research/documentation)
exec <项目目录>         # 执行/推进 (自动分析/扫描/生成)
inspect <目录>          # 代码审查 (Markdown + HTML 报告)
projects [--json|--stats]  # 项目总览
dashboard              # 生成动态仪表盘 HTML
```

### 🔍 检索/辅助

```bash
search <关键词>         # 双路搜索 (知识库 + external 参考)
exsearch <关键词>       # 搜索 51 个 external prompt 文件
domains [需求]          # 列出/匹配能力域
template <域>           # 打印能力域模板
phase <1-8>            # 查看阶段资产
status                 # 系统体检
scan                   # 能力扫描
```

### 📱 设备控制

```bash
cu status              # 检查 AccessibilityService 状态
cu screen              # 截图 + 屏幕结构
cu tap <文本>           # 点击文字
cu tap-xy <x> <y>      # 点击坐标
cu type <文本>          # 输入文字
cu key <key>           # 按键 (home/back/enter)
cu cu "<指令>"          # 自治模式: AI 驱动操控手机
```

### 🌐 MCP 服务器

```bash
mcp                    # stdio 模式 (Claude Desktop/Code)
mcp --port 8080        # HTTP/SSE 模式
```

27 个 MCP 工具，覆盖 Android shell、生图、UI 自动化、项目审查等。

---

## 能力域 (6 个)

| 能力域 | 工作流 | 默认阶段 |
|---|---|---|
| `data` 数据分析 | brief → exec → 自动分析 CSV/JSON | P3 编码 |
| `security` 安全审计 | scope → exec → 静态扫描 + 报告 | P4 审核 |
| `creative` 创意设计 | brief → exec → 3 方向 prompt → generate 出图 | P2 设计 |
| `film` 影视创作 | brief → exec → 7 镜分镜 → generate 视频 | P2 设计 |
| `research` 研究调研 | sources → exec → LLM 对比矩阵 + 报告 | P2 设计 |
| `documentation` 文档生成 | checklist → exec → LLM 文档草稿 | P8 知识库 |

### 完整工作流示例

```bash
# 1. 创建项目
omni scaffold creative "产品海报设计"

# 2. 编辑 brief.md
# - 用途: 品牌海报
# - 受众: 年轻用户
# - 尺寸/平台: 16:9
# - 风格: 极简科技感

# 3. 自动生成 prompts
omni exec /var/minis/workspace/omni-projects/产品海报设计

# 4. 出图
omni generate /var/minis/workspace/omni-projects/产品海报设计 A

# 5. 查看总览
omni projects
omni projects --stats
```

---

## 自然语言入口

不用记命令，直接说话：

| 你说 | 实际执行 |
|---|---|
| `"画一只柯基 --style ghibli"` | `gen-image 一只柯基 --style ghibli` |
| `"项目完成的怎么样"` | `projects --stats` |
| `"体检一下"` | `status` |
| `"帮我搜一下 debug"` | `search debug` |
| `"审查一下代码安全"` | `inspect` |

---

## 技术栈

- **语言**: Python 3.12 (纯标准库, 无框架依赖)
- **图片**: Pillow (本地处理) + Agnes API (生图)
- **视频**: Agnes API (异步任务, 轮询)
- **UI 自动化**: Android AccessibilityService + Shizuku
- **LLM**: deepseek-v4-flash (prompt 增强/路由)
- **MCP**: 原生 JSON-RPC 实现 (stdio + SSE 传输)
- **测试**: 17 个单元测试 (unittest)

## 数据

- 代码: ~2594 行 Python
- 外部参考: 51 个 agent prompt 文件
- 知识库: 6 个条目 (concepts/patterns/decisions/prompts)
- 模板: 6 个能力域 prompt 模板

## 文件结构

```
skills/cycle-agent/
├── omni.py              # 主 CLI (2594 行)
├── mcp_server.py        # MCP 服务器 (27 工具)
├── computer_use.py      # Android 设备控制
├── healthcheck.py       # 系统体检
├── capability-scanner.py # 能力扫描
├── kb-retrieve.py       # 知识检索
├── build-index.py       # external 索引生成
├── templates/
│   └── analyze_data.py  # 数据分析模板脚本
├── tests/
│   └── test_omni_cli.py # 单元测试 (17 个)
├── external/            # 51 个外部 prompt 文件
│   ├── INDEX.json
│   ├── gsd-*/  lattice-*/  ring-*/  night-*/
├── docs/
│   └── runbook.md       # 使用手册
├── README.md
├── ROADMAP.md
└── SKILL.md
```
