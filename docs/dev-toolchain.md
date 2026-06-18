# 开发工具链

> 项目级开发辅助命令 — 统计 / 测试 / 检查 / 清理

## 用法

```bash
omni dev <命令> [参数]
```

---

## 1. `dev stats` — 项目统计

查看整个 Minis 项目的全景数据。

```bash
omni dev stats
```

输出内容：

| 指标 | 说明 |
|---|---|
| 技能总数 | `/var/minis/skills/` 下的所有技能目录 |
| 独立 git 仓库 | 子技能自带的 `.git`（嵌套 Git） |
| Python / Shell / Markdown | 各语言文件数和行数 |
| 总大小 | 不含 `.git` 的磁盘占用 |
| 各技能文件数 | 前 12 个技能的文件量级 |
| 磁盘 | 系统磁盘使用率 |

典型输出：

```text
📊 Minis 项目统计

  技能总数:      26
  独立 git 仓库:  12 个

  Python:        282 个文件
  Shell:         118 个文件
  Markdown:      2557 个文件 (438785 行)
  总大小:        156MB

  磁盘: 85% 已用 (402.7G/476.2G)
```

---

## 2. `dev test` — 运行测试

```bash
omni dev test
```

运行 `cycle-agent` 下的全部单元测试（17 个），显示详细结果和退出码。

---

## 3. `dev lint` — Python 编译检查

扫描整个项目（不包括 `.git`、`node_modules`、`__pycache__` 等），对所有 `.py` 文件做 `py_compile` 编译检查。

```bash
omni dev lint
```

成功输出：

```text
✅ 全部 280 个 Python 文件编译通过
```

有错误时会逐文件列出。

---

## 4. `dev clean` — 清理临时文件

清理生图和 workspace 产生的临时无用文件。

```bash
omni dev clean
```

清理项：

| 类型 | 位置 | 说明 |
|---|---|---|
| 本地处理图 | `attachments/proc-*.png` | `--process` 产生的中间文件 |
| 临时 HTML | `workspace/*.html` | 测试产物 |
| 残留 Git 临时文件 | `.git` 内的 `.l2s.tmp*` | 只报告不删除 |

同时报告：

- 嵌套 Git 仓库数量和位置
- 备份文件大小

---

## 5. `dev check` — 全面健康检查

一次运行覆盖 5 个维度：

```bash
omni dev check
```

| 维度 | 检测项 |
|---|---|
| 磁盘 | 使用率百分比，超过 90% 报警 |
| 嵌套 Git | 检测并列出所有独立 `.git` 仓库 |
| Python 编译 | `cycle-agent` 内所有 `.py` 文件编译检查 |
| 测试 | 运行全部单元测试 |
| External 索引 | INDEX.json 是否完整 |

输出示例：

```text
✅ 磁盘: 85% 已用
⚠️ 嵌套 git 仓库: 12 个
✅ Python 编译: 0 错误
✅ 测试: OK
✅ external 索引: 51 个文件
```

---

## 6. `dev info <路径>` — 文件/目录信息

```bash
omni dev info /var/minis/skills/cycle-agent
omni dev info /var/minis/skills/cycle-agent/omni.py
```

- 目录：显示文件数（按类型分类）、大小、是否独立 Git 仓库
- 文件：显示大小

---

## 7. `dev find <关键词>` — 搜索文件

```bash
omni dev find "README"
omni dev find "SKILL"
```

搜索整个项目（忽略 `.git`、备份目录等），结果按大小倒序排列，最多 60 条。

---

## 设计说明

`dev` 命令是 Minis 项目中 `cycle-agent` 技能的一部分（`skills/cycle-agent/dev.py`），但它的作用范围是整个 `/var/minis/` 项目。

不依赖任何外部工具（如 `ruff`、`black`、`pylint`），全部基于：

- Python 标准库
- `py_compile`
- `unittest`
- `df -h`

如需更深入的代码质量检查（格式化、类型检查、安全扫描），建议安装：

```bash
pip install ruff mypy bandit
```

然后在 `dev.py` 中添加对应命令。
