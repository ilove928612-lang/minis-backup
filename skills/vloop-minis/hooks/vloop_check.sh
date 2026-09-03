#!/bin/bash
# vloop_check — 检查是否需要触发 vloop
# 当用户消息包含特定关键词时触发

VLOOP_DIR="${VLOOP_DIR:-.vloop}"
CONFIG="$VLOOP_DIR/loop.json"
STATE="$VLOOP_DIR/state.json"

# 读取用户消息 (从环境变量或 stdin)
MESSAGE="${VLOOP_MESSAGE:-}"
if [ -z "$MESSAGE" ] && ! sys.stdin.isatty 2>/dev/null; then
    MESSAGE=$(cat 2>/dev/null | head -1000)
fi

# 检查是否已有运行的 vloop
if [ -f "$STATE" ]; then
    PHASE=$(jq -r '.phase // "none"' "$STATE" 2>/dev/null)
    if [ "$PHASE" != "none" ] && [ "$PHASE" != "cancelled" ] && [ "$PHASE" != "done" ]; then
        echo "[vloop] 已有运行的循环: $PHASE"
        exit 0
    fi
fi

# 检查是否包含 vloop 触发关键词
TRIGGER_PATTERNS="vloop|loop.*run|迭代.*执行|自动.*循环|无人.*值守"
if echo "$MESSAGE" | grep -iqE "$TRIGGER_PATTERNS"; then
    echo "[vloop] 检测到触发关键词，建议运行: /vloop run"
    exit 0
fi

# 检查 loop.json 是否存在
if [ -f "$CONFIG" ]; then
    PROJECT=$(jq -r '.project // "unknown"' "$CONFIG" 2>/dev/null)
    echo "[vloop] 已配置项目: $PROJECT — 运行 /vloop run 启动"
fi

exit 0
