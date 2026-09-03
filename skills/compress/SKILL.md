---
name: compress
description: "文本压缩/摘要 — 使用 contextcram 将长文本压缩为保留关键信息的精简版本。触发: 压缩/摘要/总结/提炼/收敛/context/压缩上下文/减少token"
---

# Compress Skill

使用 `contextcram` 压缩长文本，减少 token 消耗。

## 快速使用

```python
import contextcram
cramer = contextcram.ContextCram()
compressed = cramer.compress("长文本内容", ratio=0.5)
print(compressed)
```

## CLI 使用

```bash
# 从文件压缩
python3 /var/minis/skills/compress/scripts/compress.py input.txt --percent 50 --output compressed.txt

# 从标准输入
echo "长文本..." | python3 /var/minis/skills/compress/scripts/compress.py --percent 50

# JSON 输出（含压缩率）
echo "长文本..." | python3 /var/minis/skills/compress/scripts/compress.py --percent 50 --json
```

## 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--percent` | 50 | 压缩目标百分比 (0-100) |
| `--output` | stdout | 输出文件路径 |
| `--method` | auto | 压缩方法: auto/simple |
| `--json` | false | JSON 格式输出 |