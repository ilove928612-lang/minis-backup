# Cycle-Agent / Omni-Agent

Omni-Agent 是 Minis 本地环境里的能力组织层：用 8 阶段循环把诊断、设计、编码、审核、验证、调试、优化、知识沉淀串起来。

## 快速开始

```bash
cd /var/minis/skills/cycle-agent
python3 omni.py status
python3 omni.py route "你的需求"
python3 omni.py run "你的需求"
python3 omni.py inspect /var/minis/skills/cycle-agent
python3 omni.py domains "帮我分析 CSV 数据"
python3 omni.py template security
python3 omni.py scaffold data 销售数据分析
python3 omni.py exec /var/minis/workspace/omni-projects/销售数据分析
python3 omni.py projects
python3 omni.py dashboard
```

## 关键文件

- `SKILL.md` — Minis 技能入口
- `omni.py` — 统一 CLI
- `omni-architecture.md` — 现实版架构说明
- `ROADMAP.md` — 推进路线图
- `docs/runbook.md` — 使用手册
- `external/INDEX.json` — 51 个外部参考文件的轻量索引
- `kb-retrieve.py` — knowledge + external 双路检索
- `healthcheck.py` — 健康检查
- `capability-scanner.py` — 能力扫描

## 设计原则

1. 主轴只用 8 阶段，不混用多套术语。
2. external/ 是参考库，不预读，按需最多读 1-2 个文件。
3. 不做后台自主探索，平台不支持 agent-on-timer。
4. 不自动 git commit。
5. 不假装语义搜索；当前是关键词检索。
