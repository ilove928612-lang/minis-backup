#!/bin/bash
# vloop-minis — DSH 集成版 vloop 入口
# 包装 three-style-loop 的 vloop.sh

set -u

VLOOP_DIR="${VLOOP_DIR:-.vloop}"
TPL_DIR="/root/three-style-loop/templates"
SCRIPTS_DIR="/root/three-style-loop/scripts"
HOOKS_DIR="/var/minis/skills/vloop-minis/hooks"
CONFIG="$VLOOP_DIR/loop.json"
STATE="$VLOOP_DIR/state.json"

# 检查 prerequisites
check_prereqs() {
  command -v jq >/dev/null 2>&1 || { echo "ERROR: jq required"; exit 1; }
  command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 required"; exit 1; }
  command -v git >/dev/null 2>&1 || { echo "ERROR: git required"; exit 1; }
}

# 触发 hook
trigger_hook() {
  local hook_name="$1"
  shift
  local hook_file="$HOOKS_DIR/$hook_name"
  if [ -f "$hook_file" ]; then
    chmod +x "$hook_file" 2>/dev/null
    export VLOOP_HOOK="$hook_name"
    export "$@"
    "$hook_file" "$@" 2>/dev/null || true
  fi
}

# 检查是否需要自动触发
auto_trigger_check() {
  local message="$1"
  
  # 检查是否已有运行的 vloop
  if [ -f "$STATE" ]; then
    local phase
    phase=$(jq -r '.phase // "none"' "$STATE" 2>/dev/null)
    if [ "$phase" != "none" ] && [ "$phase" != "cancelled" ] && [ "$phase" != "done" ]; then
      echo "[vloop] 已有运行的循环: $phase"
      return 0
    fi
  fi
  
  # 检查触发关键词
  if echo "$message" | grep -iqE "vloop|loop.*run|迭代.*执行|自动.*循环|无人.*值守|three.layer"; then
    echo "[vloop] 检测到触发关键词"
    return 0
  fi
  
  # 检查配置
  if [ -f "$CONFIG" ]; then
    local project
    project=$(jq -r '.project // "unknown"' "$CONFIG" 2>/dev/null)
    echo "[vloop] 已配置项目: $project — 运行 /vloop run 启动"
  fi
  
  return 1
}

# setup 命令
cmd_setup() {
  echo "=== vloop-minis: /vloop setup ==="
  echo ""
  echo "请按提示配置以下项目:"
  echo ""
  echo "1. 项目名 (project):"
  read -r project
  project="${project:-CHANGE_ME}"
  
  echo "2. 执行后端 (executor):"
  echo "   可选: claude, codex, opencode, gemini, aider, copilot, cursor-agent, droid, amp, qwen, goose, kiro-cli"
  read -r executor
  executor="${executor:-claude}"
  
  echo "3. 验证后端 (judge) — 建议不同 backend:"
  read -r judge
  judge="${judge:-codex}"
  
  echo "4. 最大迭代次数:"
  read -r max_iter
  max_iter="${max_iter:-30}"
  
  # 创建配置
  mkdir -p "$VLOOP_DIR"
  cat > "$CONFIG" << EOF
{
  "version": 1,
  "project": "$project",
  "mode": "A",
  "backends": {
    "executor": { "backend": "$executor", "model": "", "danger": false },
    "judge": { "backend": "$judge", "readonly": true }
  },
  "gates": [
    { "name": "test", "cmd": "echo 'test gate'" }
  ],
  "caps": {
    "max_iterations": $max_iter,
    "max_redesign_rounds": 3,
    "budget_usd": 20,
    "iteration_timeout_s": 1800
  }
}
EOF
  
  echo ""
  echo "✅ 配置已保存到: $CONFIG"
  echo ""
  echo "下一步: 运行 /vloop run 启动循环"
}

# run 命令
cmd_run() {
  local mode="${1:-}"
  
  # 检查配置
  if [ ! -f "$CONFIG" ]; then
    echo "ERROR: 未配置 vloop — 先运行 /vloop setup"
    return 1
  fi
  
  # 触发 pre_run hook
  local max_iter
  max_iter=$(jq '.caps.max_iterations // 30' "$CONFIG" 2>/dev/null)
  trigger_hook "pre_run" "VLOOP_PROJECT=$(jq -r '.project' "$CONFIG")" "VLOOP_MAX_ITERATIONS=$max_iter"
  
  # 初始化 state
  if [ ! -f "$STATE" ]; then
    mkdir -p "$VLOOP_DIR"
    cat > "$STATE" << EOF
{"phase":"implement","iteration":0,"round":0,"redesign_rounds":0,"breaker_trips":0,"no_progress":0,"same_error":0,"last_hash":"","last_error_sig":"","cost_usd":0,"base_commit":"HEAD","worktree":"$(pwd)","started_at":"$(date -u '+%Y-%m-%dT%H:%M:%SZ')","started_epoch":$(date +%s),"resume_used":false,"spec_vetted":false,"hunt_done":false,"deslop_done":false,"oracle_task":"","ledger":[]}
EOF
  fi
  
  # 调用 vloop.sh
  cd "$(pwd)"
  export VLOOP_DIR
  export SCRIPTS_DIR
  export TPL_DIR
  
  if [ "$mode" = "--unattended" ]; then
    echo "=== vloop-minis: 后台运行模式 ==="
    nohup bash "$SCRIPTS_DIR/vloop.sh" > "$VLOOP_DIR/run.log" 2>&1 &
    local pid=$!
    echo "PID: $pid"
    echo "日志: $VLOOP_DIR/run.log"
    echo "$pid" > "$VLOOP_DIR/.pid"
  else
    echo "=== vloop-minis: 交互运行模式 ==="
    bash "$SCRIPTS_DIR/vloop.sh"
  fi
  
  local exit_code=$?
  
  # 触发 post_run hook
  trigger_hook "post_run" "VLOOP_EXIT_CODE=$exit_code"
  
  return $exit_code
}

# status 命令
cmd_status() {
  if [ ! -f "$STATE" ]; then
    echo "No active vloop session"
    return 1
  fi
  
  echo "=== vloop-minis: Status ==="
  jq '{
    phase: .phase,
    iteration: .iteration,
    round: .round,
    redesign_rounds: .redesign_rounds,
    cost_usd: .cost_usd,
    breaker_trips: .breaker_trips
  }' "$STATE" 2>/dev/null
  
  echo ""
  echo "Plan progress:"
  if [ -f "$VLOOP_DIR/plan.md" ]; then
    local passed total
    passed=$(grep -c '^- \[x\]' "$VLOOP_DIR/plan.md" 2>/dev/null || echo "0")
    total=$(grep -c '^- \[' "$VLOOP_DIR/plan.md" 2>/dev/null || echo "0")
    echo "$passed / $total tasks completed"
  else
    echo "0 / 0 tasks completed"
  fi
}

# resume 命令
cmd_resume() {
  if [ ! -f "$STATE" ]; then
    echo "ERROR: No vloop session to resume"
    return 1
  fi
  
  echo "=== vloop-minis: Resuming ==="
  echo "请编辑 .vloop/prd.json 或回答 .vloop/AWAITING_HUMAN.md 中的问题"
  echo "然后运行 /vloop resume"
  
  # 清除 awaiting_human 标记
  jq '.phase = "implement"' "$STATE" > "$STATE.tmp" && mv "$STATE.tmp" "$STATE"
  
  cmd_run
}

# cancel 命令
cmd_cancel() {
  if [ ! -f "$STATE" ]; then
    echo "No active vloop session"
    return 1
  fi
  
  echo "=== vloop-minis: Cancelling ==="
  jq '.phase = "cancelled"' "$STATE" > "$STATE.tmp" && mv "$STATE.tmp" "$STATE"
  
  # 清理 PID 文件
  rm -f "$VLOOP_DIR/.pid"
  
  echo "Cancelled"
}

# auto 命令 — 自动触发检查
cmd_auto() {
  local message="${1:-}"
  auto_trigger_check "$message"
}

# main
case "${1:-}" in
  setup)
    cmd_setup
    ;;
  run)
    cmd_run "${2:-}"
    ;;
  status)
    cmd_status
    ;;
  resume)
    cmd_resume
    ;;
  cancel)
    cmd_cancel
    ;;
  auto)
    cmd_auto "${2:-}"
    ;;
  *)
    echo "vloop-minis — DSH 集成版 vloop"
    echo ""
    echo "Usage: vloop-minis <command> [args]"
    echo ""
    echo "Commands:"
    echo "  setup      配置 vloop (创建 loop.json)"
    echo "  run [opts] 运行循环 (--unattended 后台模式)"
    echo "  status     查看状态"
    echo "  resume     继续 (人类审核后)"
    echo "  cancel     取消"
    echo "  auto [msg] 自动触发检查"
    ;;
esac
