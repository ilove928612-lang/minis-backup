# Omni-Agent Runbook

## 一句话
`omni.py` 是 Omni-Agent 的本地命令入口，把健康检查、能力扫描、路由、检索、阶段资产和仪表盘集中到一个 CLI。

## 常用命令

```bash
cd /var/minis/skills/cycle-agent

# 体检
python3 omni.py status

# 能力扫描
python3 omni.py scan

# 判断一个需求该走哪个阶段
python3 omni.py route "审查这个项目的代码质量"

# 生成一份执行计划，并保存到 workspace/omni-runs/
python3 omni.py run "推进 omni agent 项目"

# 查知识库 + external 参考资料
python3 omni.py search "debug bug"

# 看某个阶段有哪些参考资产
python3 omni.py phase 4

# 查看已建能力域模板，或根据需求匹配模板
python3 omni.py domains
python3 omni.py domains "帮我分析 CSV 数据"

# 打印某个模板内容
python3 omni.py template security
python3 omni.py template "帮我设计海报"

# 创建能力域项目骨架
python3 omni.py scaffold data 销售数据分析
python3 omni.py scaffold "写一个30秒短视频分镜"

# 执行/推进 scaffold 工作区
python3 omni.py exec /var/minis/workspace/omni-projects/销售数据分析

# 数据项目：把 CSV/TSV/JSON 放入 data/ 后 exec 会自动生成 summary/report/chart
cp your.csv /var/minis/workspace/omni-projects/销售数据分析/data/
python3 omni.py exec /var/minis/workspace/omni-projects/销售数据分析

# 安全项目：在 scope.md 填审计对象后 exec 自动生成 audit.md 和 security-findings.json
python3 omni.py scaffold security cycle-agent安全审计
# 编辑 scope.md: - 审计对象: /var/minis/skills/cycle-agent
python3 omni.py exec /var/minis/workspace/omni-projects/cycle-agent安全审计

# 文档项目：在 checklist.md 填文档对象后 exec 自动生成 draft.md
python3 omni.py scaffold documentation cycle-agent文档
# 编辑 checklist.md: - 文档对象: /var/minis/skills/cycle-agent
python3 omni.py exec /var/minis/workspace/omni-projects/cycle-agent文档

# 影视项目：在 brief.md 填平台/时长/受众/情绪后 exec 自动生成 storyboard/prompts
python3 omni.py scaffold film 短视频分镜
# 编辑 brief.md: - 平台/时长: 抖音/30s
python3 omni.py exec /var/minis/workspace/omni-projects/写一个30秒短视频分镜

# 查看所有 scaffold 项目状态
python3 omni.py projects

# 生成动态仪表盘
python3 omni.py dashboard
```

## 运行原则

1. 主轴只用 8 阶段：诊断 → 设计 → 编码 → 审核 → 验证 → 调试 → 优化 → 知识库。
2. external/ 51 个文件只作为参考库，不预读。
3. 每次最多读取 1-2 个 external 文件，避免上下文爆炸。
4. Git 不自动提交；用户明确说“不动”。
5. 不做后台自主探索，Minis 平台不支持 agent-on-timer。

## Run 模式

`omni.py run <需求>` 会：
- 识别需求属于哪个 Phase
- 匹配能力域模板（security/data/creative/film/research/documentation）
- 推荐最多 2 个参考资产
- 生成能力域专用执行检查清单
- 给出预期产物、验证标准和输出位置
- 写入 `/var/minis/workspace/omni-runs/*.md`

示例：
```bash
python3 omni.py run "帮我分析 CSV 数据并画图"
python3 omni.py run "审计这个项目有没有安全漏洞"
python3 omni.py run "写一个30秒短视频分镜"
```

## 输出位置

- Run Plan: `/var/minis/workspace/omni-runs/`
- Dashboard: `/var/minis/knowledge/dashboard.html`
- External 索引: `/var/minis/skills/cycle-agent/external/INDEX.json`
