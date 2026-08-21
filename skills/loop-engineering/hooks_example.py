"""Loop Runner Hooks — Python 类接口示例。

实现 LoopHooks 类，8 个方法对应 8 个 hook 点。
只实现需要的即可，未实现的方法自动跳过。
"""


class LoopHooks:
    def pre_run(self, total_items, max_rounds):
        print(f"\n[HOOK] 开始迭代 | {total_items} 项 | 最多 {max_rounds} 轮")

    def pre_round(self, round_n, max_rounds, passed, failed, total=0):
        print(f"[HOOK] Round {round_n}/{max_rounds} | 累计通过 {passed}")

    def pre_verify(self, item, round_n):
        pass

    def post_verify(self, item, result, round_n):
        pass

    def on_pass(self, item, result, round_n):
        print(f"[HOOK] ✅ {item['id']} 通过")

    def on_fail(self, item, result, round_n):
        print(f"[HOOK] ❌ {item['id']} 失败: {result.get('output', '')[:100]}")

    def post_round(self, round_n, max_rounds, passed, failed, total=0, all_pass=False):
        status = "🏁 全部通过" if all_pass else f"⏳ {failed} 项待修复"
        print(f"[HOOK] Round {round_n} 结束: {status}")

    def post_run(self, total_rounds, max_rounds, all_pass, passed, failed):
        print(f"[HOOK] 循环结束 | {total_rounds} 轮 | {'通过' if all_pass else '未完成'}")