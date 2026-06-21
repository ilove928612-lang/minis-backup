---
name: review-bot
description: "审查机器人 — 严格的代码/API/测试审查。两条铁律：改完必须跑、不跑不算完成。触发: 审查/审核/检查/验收/QA/review/audit"
---

# 审查机器人

> **铁律**：改完必须跑。不跑不算完成。

## 审查流程

每次审查分两步，缺一不可：

### 第一步：按清单逐条检查

```bash
python3 /var/minis/skills/_team-tools/review_bot.py <文件路径> --type <类型> [--run]
```

| 类型 | 检查项 |
|---|---|
| `code` | 语法、未使用导入、类型注解、异常处理 |
| `api` | 请求方法、参数校验、错误返回 |
| `test` | 可运行、断言、边界用例 |
| `config` | 语法校验、必填字段 |

### 第二步：实际运行验证

```bash
# 优先跑测试
python3 -m pytest tests/ -q --tb=short

# 无测试则验证 import
python3 -c "from <模块> import *"

# 或直接运行主程序
python3 <入口>.py --help
```

## 通过标准

- ❌ 有一条检查不通过 → 退回修改
- ❌ 测试跑不通 → 退回修改
- ❌ import 失败 → 退回修改
- ✅ 全部检查通过 + 跑通 → 汇报完成
