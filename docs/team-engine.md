# Team Engine — 多 Agent 团队协作引擎

命令：

```bash
omni team "目标" [--rounds N]
```

## 核心角色

- **Orchestrator 主脑**：规划、分派、催促、审计、汇报；不写代码。
- **coder-a / coder-b**：编码 Worker，具备 bash/read/write/edit/glob。
- **tester**：测试 Worker，负责编写/运行测试。
- **reviewer**：只读审查 Worker，无 write/edit。
- **security**：只读安全 Worker，无 write/edit。

## 流程

1. **GSD Discuss + Plan**：主脑拆解目标，推荐角色和技能，写计划文档。
2. **Plan Gate**：交互环境等待 `y/n/r`；非交互自动 `y`。
3. **Execute**：Worker 按角色认领任务，使用工具执行。
4. **Verify**：5 维审计：Spec、质量、安全、技术、架构。
5. **Ship**：团队任务完成后自动触发 `loop_engine` 最终审计。

## 任务类型

主脑规划时会给每个任务标注 `task_type`：

| 类型 | 用途 | 审计策略 |
|---|---|---|
| code | 修改代码 | 完整 5 维审计 |
| test | 编写/运行测试 | 完整 5 维审计 |
| docs | 文档修改 | 完整 5 维审计 |
| info | 信息查询/统计/解释 | 轻量完成度审计，不要求 git diff |
| review | 只读代码审查 | 轻量完成度审计 |
| security | 只读安全审计 | 轻量完成度审计 |

## 审计维度

代码类任务走完整 5 维审计：

| 维度 | 权重 | 说明 |
|---|---:|---|
| Spec 合规 | 25% | 是否按需求实现，是否缺/多/错 |
| 代码质量 | 20% | 架构、错误处理、测试、边界、可维护性 |
| 安全审计 | 20% | bandit + LLM 安全审查 |
| 技术检查 | 20% | ruff + unittest |
| 架构审查 | 15% | 主脑跨文件一致性、职责边界、副作用审查 |

信息/只读类任务走完成度 + 技术检查，不强制要求修改代码。综合评分 ≥80 通过；否则退回重做；同任务最多退回 3 次。

## Worker 通信

Worker 可以使用 `send_message` 发消息给其他 Worker 或主脑：

```text
security -> coder-a: auth.py 第45行可能存在 SQL 注入
reviewer -> coder-b: 这里职责边界不对
```

## 快速执行路径

常见机械任务不走 LLM 探索循环，直接用确定性工具完成：

- 行数/统计：`wc -l` + Python 双校验
- ruff/lint：`ruff check --fix` + `ruff check` + unittest
- 测试：`python3 -m unittest discover -s tests -q`
- 安全审计：`bandit -r`
- 只读审查：`git diff --stat` + `ruff check`

## 防探索循环

- 连续重复命令自动跳过。
- 连续多次 bash 且无 write/edit 时自动完成。
- Worker 最多 5 次工具调用后提交，避免无限探索。

## 稳定性测试

核心机制覆盖在 `tests/test_team_engine.py`：

- MessageBus 发送/消费
- Task 持久化（role / skill_name）
- 角色权限工具过滤（read_only 无 write/edit）
- Skill 推荐关键词匹配
- 架构审查 no-diff 快速通过
- Worker bash 工具执行

运行：

```bash
cd /var/minis/skills/cycle-agent
python3 -m unittest tests.test_team_engine -v
python3 -m unittest discover -s tests -q
```

## 技能调度

启动时扫描 `superpowers*/skills/*/SKILL.md`，约 25 个技能。主脑规划时可推荐技能，Worker 接任务时加载技能内容到 prompt。
