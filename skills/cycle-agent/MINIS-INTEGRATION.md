# Cycle-Agent Hook 集成到 Minis

## 当前状态
- hooks.json 已配置 UserPromptSubmit 事件
- userpromptsubmit.py 已集成三层循环
- 手动测试正常

## 集成方式

### 方式 1: Minis App 原生支持 (推荐)
需要 Minis App 开发者在以下位置调用 hook:
```python
# 在每次用户消息处理后调用
import subprocess
subprocess.run([
    "python3", 
    "/var/minis/skills/cycle-agent/hooks/handlers/userpromptsubmit.py"
], input=json.dumps({"prompt": user_message}))
```

### 方式 2: 持续监控服务 (当前方案)
```bash
# 启动监控服务
/var/minis/workspace/three-layer-loop-service.sh
```

### 方式 3: 手动触发
```bash
python3 /var/minis/workspace/loop-trigger.py "消息内容"
```

## 输出格式
```
[Three-Layer Loop]
[Risk Tier] 1 (标准风险 — 建议标准闭环：执行 → 验证 → 确认)
[Intent Type] optimize tags=[optimization]
[Confidence] 0.4
[Intent] 优化代码性能
[Route] skill=optimize action=edit_write keywords=('optimize', '优化', ...)
[Parallel] safe
```
