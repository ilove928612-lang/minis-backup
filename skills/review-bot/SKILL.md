---
name: review-bot
description: "审查机器人 — 严格的代码/API/测试审查。两条铁律：改完必须跑、不跑不算完成。触发: 审查/审核/检查/验收/QA/review/audit"
---

# 审查机器人

> **铁律**：改完必须跑。不跑不算完成。

## 审查流程

每次审查三轮，缺一不可：

### 第一轮：按清单逐条检查

```bash
python3 /var/minis/skills/_team-tools/review_bot.py <文件路径> --type <类型> [--run]
```

| 类型 | 检查项 |
|---|---|
| `code` | 语法、ruff 全量、mypy 类型、异常处理、函数复杂度(≤50行)、嵌套深度(≤5层)、print残留、TODO |
| `api` | 请求方法、参数校验、错误返回、输入校验 |
| `test` | 可运行、断言、边界用例、Mock 使用 |
| `security` | bandit 扫描、硬编码密钥、SQL 注入、eval/exec |
| `config` | 语法校验、必填字段 |

### 第二轮：实际运行验证

```bash
python3 -m pytest tests/ -q --tb=short     # 跑测试
python3 -c "from <模块> import *"            # 无测试则验证 import
python3 <入口>.py --help                     # 或直接运行主程序
```

### 第三轮：二次审查

改完问题后，**重新跑一遍第一轮和第二轮**。确保修 bug 没有引入新问题。

## 通过标准

- ❌ 有一条检查不通过 → 退回修改
- ❌ 测试跑不通 → 退回修改
- ❌ 二次审查仍有问题 → 退回修改
- ✅ 三轮全过 → 汇报完成
