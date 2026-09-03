#!/bin/sh
# Minis 上下文压缩器 wrapper — 供 minis-scheduled / 手动调用
# 每次运行自动判断是否需要压缩，输出 JSON 结果

LOG=/var/minis/shared/context_compressor/last_run.log
COMPRESSOR=/var/minis/shared/context_compressor/compressor.py

mkdir -p "$(dirname "$LOG")"

{
    echo "===== $(date -Iseconds) run start ====="
    echo "-- check --"
    python3 "$COMPRESSOR" --check 2>&1
    echo "-- run --"
    python3 "$COMPRESSOR" 2>&1
    echo "===== run end ====="
    echo ""
} >> "$LOG"

# 打印最近的 log 尾部
tail -30 "$LOG"
