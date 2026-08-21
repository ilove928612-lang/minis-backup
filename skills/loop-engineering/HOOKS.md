# ═══════════════════════════════════════════════════════════════════
# Loop Runner Hooks
# ═══════════════════════════════════════════════════════════════════
#
# 8 个 Hook 点（按执行顺序）:
#
# 1. pre_run      — 整个循环开始前（接收: total_items, max_rounds）
# 2. pre_round    — 每轮开始前（接收: round_n, max_rounds, passed, failed）
# 3. pre_verify   — 验证单项前（接收: item, round_n）
# 4. post_verify  — 验证单项后（接收: item, result, round_n）
# 5. on_pass      — 单项通过时（接收: item, result, round_n）
# 6. on_fail      — 单项失败时（接收: item, result, round_n）
# 7. post_round   — 每轮结束后（接收: round_n, max_rounds, passed, failed, all_pass）
# 8. post_run     — 整个循环结束后（接收: total_rounds, max_rounds, all_pass, passed, failed）
#
# 3 种注册方式（优先级从高到低）:
#   (1) hooks.json  — 声明式 JSON 配置
#   (2) hooks.py    — Python 类接口
#   (3) hooks/ 目录  — 每个 hook 点对应一个 shell 脚本
# ═══════════════════════════════════════════════════════════════════

# ═══ 方式 1: hooks.json（声明式，最简单）══════════════════════════
#
# 在 loop-engineering/ 根目录创建 hooks.json:
#
# {
#   "pre_run":   "echo '=== 开始迭代 ==='",
#   "post_run":  "echo '=== 迭代结束 ==='",
#   "on_pass":   "echo '✅ $item_id 通过'",
#   "on_fail":   "echo '❌ $item_id 失败'",
#   "pre_round": "echo '--- 第 $round 轮 ---'"
# }
#
# Shell 命令中可用的变量（用 $变量 形式）:
#   $item_id      — 验收项 ID (如 AC-1)
#   $item_desc    — 验收项描述
#   $item_status  — 当前状态 (passed/failed)
#   $item_output  — 验证输出 (截断 500 字符)
#   $round        — 当前轮次
#   $max_rounds   — 最大轮次
#   $passed       — 已通过数量
#   $failed       — 当前失败数量
#   $total        — 验收项总数
#   $all_pass     — 本轮是否全部通过 (true/false)

# ═══ 方式 2: hooks.py（Python 类，灵活）══════════════════════════
#
# 在 loop-engineering/ 根目录创建 hooks.py:
#
# class LoopHooks:
#     def pre_run(self, total_items, max_rounds):
#         print(f"[HOOK] 开始迭代，{total_items} 项，最多 {max_rounds} 轮")
#
#     def pre_round(self, round_n, max_rounds, passed, failed):
#         print(f"[HOOK] Round {round_n}/{max_rounds}")
#
#     def pre_verify(self, item, round_n):
#         pass
#
#     def post_verify(self, item, result, round_n):
#         pass
#
#     def on_pass(self, item, result, round_n):
#         pass
#
#     def on_fail(self, item, result, round_n):
#         pass
#
#     def post_round(self, round_n, max_rounds, passed, failed, all_pass):
#         pass
#
#     def post_run(self, total_rounds, max_rounds, all_pass, passed, failed):
#         pass

# ═══ 方式 3: hooks/ 目录（git-hooks 风格，最轻量）════════════════
#
# 在 loop-engineering/hooks/ 目录下放置与 hook 点同名的 shell 脚本:
#
#   hooks/pre_run
#   hooks/pre_round
#   hooks/pre_verify
#   hooks/post_verify
#   hooks/on_pass
#   hooks/on_fail
#   hooks/post_round
#   hooks/post_run
#
# 脚本接收环境变量（同 hooks.json 变量名），无需参数解析。
# 例如 hooks/on_pass:
#   echo "✅ $ITEM_ID 通过 (Round $ROUND)"
#
# 脚本退出码非 0 时视为 hook 失败，但不会阻塞循环执行（仅警告）。