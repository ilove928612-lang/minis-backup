# Omni-Agent Roadmap

> 目标：把 Omni-Agent 从“文档+参考库”推进成“可操作的本地智能体工作台”。
> 原则：小步交付、可验证、不依赖后台自动运行。

## 当前版本：v0.2 — 可检索参考库 + 统一 CLI

### 已完成
- 8 阶段 cycle-agent 主入口
- external 51 文件索引化：`external/INDEX.json` / `INDEX.md`
- `kb-retrieve.py` 双路检索：knowledge + external
- `healthcheck.py` 真实评分：Git 大量未提交会拉低健康度
- `capability-scanner.py` 修复 video_output 检测
- `omni.py` 统一 CLI：status / scan / search / route / phase / dashboard
- 动态 dashboard 生成到 `/var/minis/knowledge/dashboard.html`

## v0.3 — 阶段执行器 ✅ 已完成

### 目标
让 `omni.py run "用户需求"` 自动：
1. route 到阶段
2. 选 1-2 个参考资产
3. 生成“执行计划草案”
4. 给出验证清单

### 交付物
- `omni.py run <需求>`
- `docs/runbook.md`：如何使用 run 模式
- `knowledge/patterns/` 自动沉淀执行结果模板

### 验收标准
- 输入 `omni.py run "审查这个 Python 项目"`，输出包含：阶段、参考资产、检查项、下一步命令
- 不预读超过 2 个 external 文件
- 无网络也可运行

## v0.4 — 项目审查模式 ✅ 已完成

### 目标
支持审查指定目录：
`omni.py inspect /path/to/project --type python|web|generic`

### 已交付
- 文件树摘要
- 依赖/入口点/测试文件识别
- P0/P1/P2/P3 问题清单
- 建议修复顺序
- 安全边界：只允许扫描 `/var/minis` 或 `/var/minis/mounts` 下目录
- 忽略 `.git/node_modules/external/backups`，避免误扫参考库和临时文件
- 最小单元测试：`tests/test_omni_cli.py`

### 验收结果
- `python3 -m unittest discover -s tests -v` ✅ 5/5 通过
- `python3 omni.py inspect /var/minis/skills/cycle-agent` ✅ 无明显结构性问题
- 输出 markdown 报告到 `/var/minis/workspace/omni-inspections/`

## v0.5 — 能力域模板补齐 ✅ 已完成

### 已完成域
- 安全审计：`knowledge/prompts/security-audit.md`，默认 Phase 4 审核
- 数据分析：`knowledge/prompts/data-analysis.md`，默认 Phase 3 编码/分析执行
- 创意设计：`knowledge/prompts/creative-design.md`，默认 Phase 2 设计
- 影视创作：`knowledge/prompts/film-creation.md`，默认 Phase 2 设计
- 研究调研：`knowledge/prompts/research.md`，默认 Phase 2 设计
- 文档生成：`knowledge/prompts/documentation.md`，默认 Phase 8 知识库

### 已交付
- `knowledge/prompts/DOMAIN-INDEX.json`
- `omni.py domains [需求]`：列出或匹配能力域模板
- `omni.py template <domain|需求>`：打印模板内容
- `omni.py route/run` 会显示命中的能力域模板
- Phase 资产排序优化，避免数据分析先推荐 secure-coding

### 验收结果
- 数据分析需求 → Phase 3 + data-analysis 模板 ✅
- 安全审计需求 → Phase 4 + security-audit 模板 ✅
- 创意设计需求 → Phase 2 + creative-design 模板 ✅
- 影视创作需求 → Phase 2 + film-creation 模板 ✅
- 研究调研需求 → Phase 2 + research 模板 ✅
- 文档生成需求 → Phase 8 + documentation 模板 ✅

## v0.6 — 能力域专用 Run Plan ✅ 已完成

### 目标
让 `omni.py run <需求>` 不只生成通用 Phase 检查清单，而是根据命中的能力域生成专业执行计划。

### 已交付
- `domain_run_sections()`：为 security/data/creative/film/research/documentation 提供专用 checklist / outputs / validation
- `make_run_plan()` 自动融合能力域模板路径、专用检查清单、预期产物、验证标准、输出位置
- 数据/创意/影视类任务自动提示媒体产物保存到 `/var/minis/attachments/` 并用 `![]()` 内联展示

### 验收结果
- `omni.py run "帮我分析 CSV 数据并画图"` 输出数据质量、图表、脚本、报告的专用计划 ✅
- `omni.py run "审计这个项目有没有安全漏洞"` 输出安全审计边界、敏感信息、鉴权、输入处理检查 ✅
- 单元测试覆盖 `make_run_plan` 专用输出 ✅

## v0.7 — 一键 Scaffold 工作区 ✅ 已完成

### 目标
让 Omni-Agent 不只生成计划，还能为能力域任务创建可执行项目骨架。

### 已交付
- `omni.py scaffold <domain|需求> <项目名>`
- 输出目录：`/var/minis/workspace/omni-projects/<项目名>/`
- 自动生成 `plan.md`，内容来自 v0.6 专用 Run Plan
- 每个能力域生成专用文件：
  - data: `analyze.py`, `data/`, `report.md`, `outputs/`
  - security: `scope.md`, `audit.md`
  - creative: `brief.md`, `prompts.md`
  - film: `brief.md`, `storyboard.md`, `prompts.md`
  - research: `sources.md`, `matrix.md`, `report.md`
  - documentation: `draft.md`, `checklist.md`

### 验收结果
- `omni.py scaffold data 销售数据分析` ✅ 创建数据分析工作区
- `omni.py scaffold "写一个30秒短视频分镜"` ✅ 自动识别 film 并创建分镜工作区
- scaffold 单元测试已加入 ✅

## v0.8 — 一键 Exec 工作区推进 ✅ 已完成

### 目标
对 scaffold 创建的工作区执行下一步：能跑脚本的就跑，不能跑的生成状态报告和下一步提示。

### 已交付
- `omni.py exec <项目目录>`
- 自动识别 scaffold 能力域：data/security/creative/film/research/documentation
- data 项目：自动寻找 `data/*.csv|*.tsv|*.json` 并执行 `analyze.py`
- 非可执行域：生成 `outputs/execution.md`，说明下一步应填写的文件和动作
- 所有执行报告写入 `<项目>/outputs/execution.md`
- 安全边界沿用 `safe_project_path()`：只允许 `/var/minis` 或 mounts 下目录

### 验收结果
- 数据项目无输入时提示放入数据文件 ✅
- 数据项目有 `sample.csv` 时成功执行 `analyze.py` ✅
- 影视项目生成 brief/storyboard/prompts 下一步提示 ✅
- 单元测试覆盖 scaffold 域识别 ✅

## v0.9 — 数据项目真实自动分析 ✅ 已完成

### 目标
把 data scaffold 的 `analyze.py` 从提示脚本升级成真实基础分析器。

### 已交付
- 支持 CSV/TSV/JSON 表格读取（标准库 csv/json，无 pandas 依赖）
- 自动生成：
  - `outputs/summary.json`
  - `outputs/report.md`
  - `/var/minis/attachments/<数据名>-chart.png`
- 自动识别数值列，计算 count/min/max/sum/mean
- 统计缺失值和重复行
- 用 matplotlib Agg 生成柱状图/折线图
- 报告中用 `![chart](minis://attachments/xxx.png)` 内联图表

### 验收结果
- `sample.csv` 成功分析 ✅
- 生成 `summary.json` / `report.md` / `sample-chart.png` ✅
- `omni.py exec <数据项目>` 能运行分析并写 execution.md ✅

## v1.0 — 项目总览与状态清单 ✅ 已完成

### 目标
管理所有 scaffold 工作区，快速看到每个项目的能力域、执行状态、产物状态和下一步。

### 已交付
- `omni.py projects`
- 扫描 `/var/minis/workspace/omni-projects/`
- 输出表格字段：项目、域、plan、exec、report、chart、下一步
- 写入 `/var/minis/workspace/omni-projects/PROJECTS.md`
- 数据项目可识别是否已有数据文件、summary/report/chart
- 非数据项目输出对应下一步（brief/storyboard/scope/draft 等）

### 验收结果
- `销售数据分析` 显示 data、plan✅、exec✅、report✅、chart✅ ✅
- `写一个30秒短视频分镜` 显示 film、plan✅、exec✅、下一步填写 brief/storyboard ✅
- 单元测试覆盖 `project_status()` ✅

## v1.1 — 安全项目静态初筛 ✅ 已完成

### 目标
把 security scaffold 从手动填写 audit.md 升级成可执行的基础静态安全初筛。

### 已交付
- `scope.md` 中填写 `审计对象: /var/minis/...` 后，`omni.py exec <安全项目>` 自动扫描
- 规则覆盖：
  - 疑似硬编码密钥/密码/token
  - `subprocess(..., shell=True)`
  - `eval()` / `exec()`
  - `pickle.load/loads`
  - `yaml.load`
  - `verify=False`
  - debug=true
  - CORS `*`
- 输出：
  - `audit.md`
  - `outputs/security-findings.json`
  - `outputs/execution.md`
- 过滤 SECURITY_PATTERNS 规则表自身造成的自举误报

### 验收结果
- `cycle-agent安全审计` 扫描 `/var/minis/skills/cycle-agent` 成功 ✅
- 发现 2 个 P1：`subprocess shell=True`（healthcheck.py / omni.py）✅
- 规则表 `verify=False` 自举误报已过滤 ✅

## v1.2 — 文档项目基础生成器 ✅ 已完成

### 目标
把 documentation scaffold 从手动写 draft/checklist 升级成可执行的文档草稿生成器。

### 已交付
- `checklist.md` 中填写 `文档对象: /var/minis/...` 后，`omni.py exec <文档项目>` 自动分析目标项目结构
- 输出：
  - `draft.md`
  - `outputs/documentation-summary.json`
  - `outputs/execution.md`
- 自动提取：项目类型、文件数、入口、依赖文件、测试、现有文档、可推断命令
- `parse_documentation_target()` 只接受明确字段，避免误把 README 中的 `/var/minis/attachments` 当目标

### 验收结果
- `cycle-agent文档` 针对 `/var/minis/skills/cycle-agent` 生成 draft 成功 ✅
- draft 包含快速开始、项目结构、测试、现有文档、常用命令、故障排查 ✅
- 单元测试覆盖目标解析 ✅

## v1.3 — 影视项目分镜生成器 ✅ 已完成

### 目标
把 film 项目从"手动写 brief/storyboard"升级成可执行的分镜初稿生成器。

### 已交付
- `brief.md` 中填写 平台/时长、受众、情绪、核心一句话 后，`omni.py exec <影视项目>` 自动生成：
  - `storyboard.md`（7 镜分镜表）
  - `prompts.md`（7 镜头视频/生图 prompt）
  - `outputs/film-summary.json`
- 自动解析复合字段：`平台/时长: 抖音/30s`、`平台/时长/受众`、`情绪/受众/时长`
- 分镜表含：镜号、时长、景别、画面、动作、镜头运动、台词/旁白、声音、备注
- 每个镜头 prompt 含：镜头类型、光线、构图、4k、无水印、无失真文字

### 验收结果
- `写一个30秒短视频分镜` 执行成功 ✅
- 平台: 抖音 / 时长: 30s / 受众: 18-35岁科技爱好者 / 情绪: 燃 ✅
- storyboard.md 含 7 镜分镜表 ✅
- prompts.md 含 7 镜头英文 prompt ✅

## v1.4 — 创意项目设计初稿生成器 ✅ 已完成

### 目标
把 creative 项目从"手动写 brief/prompts"升级成可执行的设计初稿生成器。

### 已交付
- `brief.md` 中填写 用途、受众、尺寸、风格、文案、禁忌 后，`omni.py exec <创意项目>` 自动生成：
  - `prompts.md`（3 个方向：保守/差异化/大胆）
  - `outputs/creative-summary.json`
- 自动解析复合字段：`用途/受众/尺寸/风格`、`平台/尺寸`
- 每个方向 prompt 含：用途、风格、构图、尺寸、质量约束、无水印、无失真文字
- 提示中文文字建议后期排版，每次迭代只改 1-2 个变量

### 验收结果
- `产品海报设计` 执行成功 ✅
- 用途: 产品海报 / 受众: 18-35岁 / 尺寸: 16:9 / 风格: 极简科技感 ✅
- prompts.md 含 3 个方向初稿 ✅

## v1.5 — Scaffold 项目统一 README 模板 ✅ 已完成

### 目标
让所有 scaffold 项目都有清晰的入口文档，包含能力域、使用步骤和下一步指引。

### 已交付
- 每个 scaffold 项目的 `README.md` 自动包含：
  - 能力域名称
  - 使用步骤
  - 下一步指引（填写输入文件 → exec → 查看 execution.md）
- 6 个能力域统一模板格式

### 验收结果
- 新 scaffold 项目自动包含统一 README ✅
- 包含能力域名称、使用步骤、下一步指引 ✅

## v1.6 — 创意项目真实出图 ✅ 已完成

### 目标
让 creative 项目不只是生成 prompt 文本，还能通过 Agnes 图像 API 实际出图。

### 已交付
- `omni.py generate <项目目录> [A|B|C]` — 调用 Agnes 图像 API 生成图片
- 自动读取 prompts.md 中的方向 prompt
- 支持指定单个方向或全部生成
- 图片下载到 `/var/minis/attachments/`（~1MB）
- 出图结果写入 `outputs/generation.md`，内联展示
- 自动重试一次，应对临时上游错误
- 同时支持 creative（创意设计）和 film（影视创作）项目

### 验收结果
- `omni.py generate /var/minis/workspace/omni-projects/产品海报设计 A` → 生成 1025KB PNG ✅
- 图表显示：`产品海报设计` project 现在 chart 列为 ✅
- 17/17 测试通过

## v1.7 — 影视项目分镜出图 ✅ 已完成

### 目标
让 generate 支持 film 项目，为分镜生成视觉参考画面。

### 已交付
- `omni.py generate <项目目录> shot-N` — 为分镜 shot-N 生成画面（如 shot-1、shot-2...）
- `omni.py generate <项目目录> all` — 一次生成所有镜头画面
- film 项目出图后自动触发 `sleep(2)` 避免限流
- `omni.py generate` 用法更新：creative 用 A/B/C、film 用 shot-1/shot-2.../all
- 项目总览 chart 列正确识别 film 项目出图

### 验收结果
- 影视项目出图成功：`写一个30秒短视频分镜-shot-1.png` (1423KB) ✅
- 项目总览显示影视项目 chart 列为 ✅
- 17/17 测试通过

## 不做 / 暂不做
- 后台自主探索：Minis 平台不支持 agent-on-timer
- 自动 commit：用户明确说“不动”
- 大量预下载外部仓库：避免膨胀
- 伪语义搜索：没 embedding 就不叫语义搜索

## 常用命令
```bash
cd /var/minis/skills/cycle-agent
python3 omni.py status
python3 omni.py route "推进 omni agent 项目"
python3 omni.py search "review code"
python3 omni.py phase 4
python3 omni.py dashboard
```
