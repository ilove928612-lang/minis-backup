#!/usr/bin/env python3
"""Loop Runner — BUILD → VERIFY → EVALUATE execution engine.

Extended with 8 hook points and 3 hook registration methods.

Usage:
    loop_runner.py run acceptance.md [--max 10] [--hooks path] [--no-hooks]
    loop_runner.py verify acceptance.md
    loop_runner.py status
    loop_runner.py reset
    loop_runner.py hooks list
    loop_runner.py hooks test
    loop_runner.py hooks install  — 创建 hooks/ 目录骨架
"""
import json, os, subprocess, sys, re, shutil, importlib.util
from pathlib import Path

# Register path once at module load
BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

CTX_MANAGED = os.environ.get("CTX_MANAGED", "1") != "0"
ACCEP_DEFAULT = BASE / "acceptance.md"
STATE_FILE = BASE / ".loop_state.json"
REVIEWS_DIR = BASE / ".reviews"
HOOKS_JSON = BASE / "hooks.json"
HOOKS_PY = BASE / "hooks" / "python" / "hooks.py"
HOOKS_DIR = BASE / "hooks"
ENV_HOOK_DIR = Path(os.environ["LOOP_HOOKS_DIR"]) if os.environ.get("LOOP_HOOKS_DIR") else None

HOOK_NAMES = [
    "pre_run", "pre_round", "pre_verify", "post_verify",
    "on_pass", "on_fail", "post_round", "post_run",
]


# ═══════════════════════════════════════════════════════════════════
# State
# ═══════════════════════════════════════════════════════════════════

def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"round": 0, "passed": [], "failed": [], "total_rounds": 0, "max_rounds": 10}


def save_state(s):
    STATE_FILE.write_text(json.dumps(s, indent=2, ensure_ascii=False))


def reset_state():
    state = {"round": 0, "passed": [], "failed": [], "total_rounds": 0, "max_rounds": 10}
    save_state(state)
    # Also reset context manager
    try:
        from agent.context_manager import ctx_mgr
        ctx_mgr.reset()
    except Exception:
        pass
    print("状态已重置")


# ═══════════════════════════════════════════════════════════════════
# Hook Manager
# ═══════════════════════════════════════════════════════════════════

class HookManager:
    """Dispatches events to registered hooks (json / python / dir)."""

    def __init__(self, hooks_path=None, disabled=False):
        self.disabled = disabled
        self.methods = []  # ordered list of active hook sources

        if disabled:
            return

        # Method 1: hooks.json
        p = Path(hooks_path) if hooks_path else HOOKS_JSON
        if p.exists():
            try:
                data = json.loads(p.read_text())
                self._json_hooks = {k: str(v) for k, v in data.items() if k in HOOK_NAMES}
                self.methods.append("json")
            except (json.JSONDecodeError, ValueError):
                print(f"[HOOKS] ⚠️ {p} JSON 格式错误，跳过")

        # Method 2: hooks.py
        p_py = Path(hooks_path) if hooks_path else HOOKS_PY
        if p_py.exists():
            try:
                spec = importlib.util.spec_from_file_location("user_hooks", str(p_py))
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                cls = getattr(mod, "LoopHooks", None)
                if cls:
                    self._py_hooks = cls()
                    self.methods.append("python")
            except Exception as e:
                print(f"[HOOKS] ⚠️ {p_py} 加载失败: {e}")

        # Method 3: hooks/ directory
        dir_candidates = [Path(hooks_path) if hooks_path else HOOKS_DIR]
        if ENV_HOOK_DIR:
            dir_candidates.append(ENV_HOOK_DIR)
        for p in dir_candidates:
            if p and p.exists():
                self._dir_path = p
                self.methods.append("dir")
                break

    def __bool__(self):
        return len(self.methods) > 0

    def _env_for_hook(self, item=None, round_n=0, max_rounds=10, passed=0,
                      failed=0, total=0, all_pass=False, item_output=""):
        """Build env dict for shell hooks."""
        env = {
            "ITEM_ID": item.get("id", "") if item else "",
            "ITEM_DESC": item.get("desc", "") if item else "",
            "ITEM_STATUS": item.get("status", "") if item else "",
            "ITEM_OUTPUT": item_output,
            "ROUND": str(round_n),
            "MAX_ROUNDS": str(max_rounds),
            "PASSED": str(passed),
            "FAILED": str(failed),
            "TOTAL": str(total),
            "ALL_PASS": str(all_pass).lower(),
        }
        # Also populate lowercase versions for shell scripts
        env.update({k.lower(): v for k, v in env.items()})
        return env

    def _run_json(self, name, env_str):
        """Run a hooks.json shell command with variable substitution."""
        if not hasattr(self, "_json_hooks"):
            return
        cmd = self._json_hooks.get(name)
        if not cmd:
            return
        # Replace $VAR with env values
        cmd = cmd.replace("$item_id", env_str.get("ITEM_ID", ""))
        cmd = cmd.replace("$item_desc", env_str.get("ITEM_DESC", ""))
        cmd = cmd.replace("$item_status", env_str.get("ITEM_STATUS", ""))
        cmd = cmd.replace("$item_output", env_str.get("ITEM_OUTPUT", ""))
        cmd = cmd.replace("$round", env_str.get("ROUND", ""))
        cmd = cmd.replace("$max_rounds", env_str.get("MAX_ROUNDS", ""))
        cmd = cmd.replace("$passed", env_str.get("PASSED", ""))
        cmd = cmd.replace("$failed", env_str.get("FAILED", ""))
        cmd = cmd.replace("$total", env_str.get("TOTAL", ""))
        cmd = cmd.replace("$all_pass", env_str.get("ALL_PASS", ""))
        try:
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
            output = (r.stdout + r.stderr).strip()
            if output:
                print(output)
        except Exception:
            pass  # hook failures don't block execution

    def _run_python(self, name, **kwargs):
        if not hasattr(self, "_py_hooks"):
            return
        method = getattr(self._py_hooks, name, None)
        if method:
            try:
                # Filter kwargs to match method's actual signature
                import inspect
                sig = inspect.signature(method)
                valid_params = set(sig.parameters.keys())
                filtered = {k: v for k, v in kwargs.items() if k in valid_params}
                method(**filtered)
            except Exception as e:
                print(f"[HOOKS] ⚠️ Python hook {name} 异常: {e}")

    def _run_dir(self, name, env):
        if not hasattr(self, "_dir_path"):
            return
        script = self._dir_path / name
        if script.exists() and os.access(script, os.X_OK):
            try:
                full_env = os.environ.copy()
                full_env.update(env)
                subprocess.run([str(script)], env=full_env, capture_output=True,
                               text=True, timeout=10)
            except Exception:
                pass

    def call(self, name, **kwargs):
        if self.disabled or name not in HOOK_NAMES:
            return
        env = self._env_for_hook(
            item=kwargs.get("item"),
            round_n=kwargs.get("round_n", 0),
            max_rounds=kwargs.get("max_rounds", 10),
            passed=kwargs.get("passed", 0),
            failed=kwargs.get("failed", 0),
            total=kwargs.get("total", kwargs.get("total_items", 0)),
            all_pass=kwargs.get("all_pass", False),
            item_output=kwargs.get("item_output", ""),
        )
        if "json" in self.methods:
            self._run_json(name, env)
        if "python" in self.methods:
            self._run_python(name, **kwargs)
        if "dir" in self.methods:
            self._run_dir(name, env)


# ═══════════════════════════════════════════════════════════════════
# Acceptance Parsing
# ═══════════════════════════════════════════════════════════════════

def parse_acceptance(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    items = []
    current = None
    for line in text.split("\n"):
        m = re.match(r"^##\s+(AC-\d+):\s*(.+)", line)
        if m:
            if current:
                items.append(current)
            current = {"id": m.group(1), "desc": m.group(2).strip(),
                       "type": "shell", "verify": "", "status": "pending"}
        if current and line.startswith("- type:"):
            current["type"] = line.split(":", 1)[1].strip()
        if current and line.startswith("- verify:"):
            current["verify"] = line.split(":", 1)[1].strip()
    if current:
        items.append(current)
    return items


# ═══════════════════════════════════════════════════════════════════
# Verification
# ═══════════════════════════════════════════════════════════════════

def run_verify(item):
    cmd = item["verify"]
    if not cmd:
        return {"pass": False, "output": "no verify command"}
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        ok = (r.returncode == 0)
        out = (r.stdout + "\n" + r.stderr).strip()
        return {"pass": ok, "output": out[:500], "code": r.returncode}
    except subprocess.TimeoutExpired:
        return {"pass": False, "output": "timeout"}
    except Exception as e:
        return {"pass": False, "output": str(e)}


# ═══════════════════════════════════════════════════════════════════
# Core Commands
# ═══════════════════════════════════════════════════════════════════

def cmd_verify(acceptance_path, max_rounds=None, hooks=None):
    items = parse_acceptance(acceptance_path)
    if not items:
        print(f"No acceptance criteria found in {acceptance_path}")
        return False

    state = load_state()
    if max_rounds is not None:
        state["max_rounds"] = max_rounds
    state["total_rounds"] += 1
    round_n = state["total_rounds"]

    # Auto context management (in-loop, transparent)
    if CTX_MANAGED:
        try:
            from agent.context_manager import ctx_mgr
            result = ctx_mgr.check()
            if result["action"] == "compressed":
                print(f"[CTX] 自动压缩 #{result['count']}: {result['chars_before']}→{result['chars_after']} chars")
        except Exception:
            pass

    for item in items:
        item["status"] = "pending"

    # pre_round hook
    if hooks:
        hooks.call("pre_round", round_n=round_n, max_rounds=state["max_rounds"],
                   passed=len(state["passed"]), failed=len(state["failed"]), total=len(items))

    all_pass = True
    for item in items:
        if hooks:
            hooks.call("pre_verify", item=item, round_n=round_n)
        result = run_verify(item)
        if hooks:
            hooks.call("post_verify", item=item, result=result, round_n=round_n,
                       item_output=result.get("output", ""))
        # Record verify output for context tracking
        if CTX_MANAGED:
            ctx_mgr.record(result.get("output", ""))
        if result["pass"]:
            state["passed"] = [i for i in state["passed"] if i != item["id"]]
            state["passed"].append(item["id"])
            item["status"] = "passed"
            if hooks:
                hooks.call("on_pass", item=item, result=result, round_n=round_n,
                           item_output=result.get("output", ""))
        else:
            all_pass = False
            state["passed"] = [i for i in state["passed"] if i != item["id"]]
            item["status"] = "failed"
            if hooks:
                hooks.call("on_fail", item=item, result=result, round_n=round_n,
                           item_output=result.get("output", ""))

    state["failed"] = [i["id"] for i in items if i["status"] == "failed"]
    save_state(state)

    # post_round hook
    if hooks:
        hooks.call("post_round", round_n=round_n, max_rounds=state["max_rounds"],
                   passed=len(state["passed"]), failed=len(state["failed"]),
                   total=len(items), all_pass=all_pass)

    return all_pass


def cmd_status():
    print_status()


def cmd_run(acceptance_path, max_rounds=10, hooks=None):
    max_r = int(max_rounds)
    state = load_state()
    state["max_rounds"] = max_r
    save_state(state)
    items = parse_acceptance(acceptance_path)

    if not items:
        print(f"No acceptance criteria found in {acceptance_path}")
        return False

    # pre_run hook
    if hooks:
        hooks.call("pre_run", total_items=len(items), max_rounds=max_r)

    all_pass = False
    start_round = state["total_rounds"]
    for round_n in range(1, max_r + 1):
        display_round = start_round + round_n
        print(f"\n━━━ Round {display_round}/{max_r} ━━━")
        all_pass = cmd_verify(acceptance_path, max_r, hooks=hooks)
        state = load_state()
        passed = len(state["passed"])
        total = len(items)
        print(f"  Passed: {passed}/{total}")

        if all_pass:
            print(f"\n━━━━━━━━━━━━━━━━━━━━")
            print(f"🏁 Loop 完成 ({display_round} 轮)")
            print(f"━━━━━━━━━━━━━━━━━━━━")
            break

        failed_ids = state["failed"]
        print(f"  Failed: {failed_ids}")

    if not all_pass:
        print(f"\n❌ 达到最大轮数 {max_r}，仍有 {len(state['failed'])} 项未通过")

    # post_run hook
    if hooks:
        state = load_state()
        hooks.call("post_run", total_rounds=state["total_rounds"], max_rounds=max_r,
                   all_pass=all_pass, passed=state["passed"], failed=state["failed"],
                   total=len(items))

    return all_pass


def cmd_hooks_list():
    """List registered hooks and their status."""
    print("═══ Hook 注册状态 ═══\n")
    # Check all 3 methods
    for src, p in [
        ("hooks.json (声明式)", HOOKS_JSON),
        ("hooks.py (Python 类)", HOOKS_PY),
        ("hooks/ 目录 (Shell 脚本)", HOOKS_DIR),
    ]:
        if p.exists():
            if p.suffix == ".json":
                try:
                    data = json.loads(p.read_text())
                    registered = [k for k in data if k in HOOK_NAMES]
                    print(f"  ✅ {src} — {len(registered)}/{len(HOOK_NAMES)} hook 已注册: {registered}")
                except Exception:
                    print(f"  ⚠️  {src} — JSON 格式错误")
            elif p.name == "hooks.py":
                text = p.read_text()
                methods = [name for name in HOOK_NAMES if re.search(rf"^\s*def {name}\(", text, re.MULTILINE)]
                print(f"  ✅ {src} — {len(methods)}/{len(HOOK_NAMES)} hook 已实现: {methods}")
            else:
                scripts = [p.name for p in p.iterdir() if p.is_file()]
                print(f"  ✅ {src} — {len(scripts)} 脚本: {scripts}")
        else:
            print(f"  ◻️  {src} — 未创建")

    # Check ENV_HOOK_DIR
    if ENV_HOOK_DIR:
        status = "存在" if ENV_HOOK_DIR.exists() else "不存在"
        print(f"  {'✅' if ENV_HOOK_DIR.exists() else '⚠️'}  ENV LOOP_HOOKS_DIR={ENV_HOOK_DIR} ({status})")

    print(f"\n  可用 Hook 点 ({len(HOOK_NAMES)}):")
    print(f"    {' → '.join(HOOK_NAMES)}")
    print(f"\n  CLI 参数:")
    print(f"    --hooks <path>  指定 hooks.json 或 hooks.py 路径")
    print(f"    --no-hooks      禁用所有 hooks")
    print(f"    LOOP_HOOKS_DIR=<path>  环境变量指定 hooks 目录")


def cmd_hooks_test(hooks):
    """Run all hooks in sequence to verify they work."""
    if not hooks:
        print("⚠️  未传入 hooks 对象，跳过测试")
        return
    print("═══ Hook 测试 ═══\n")
    test_item = {"id": "AC-TEST", "desc": "测试项", "status": "pending"}
    test_result = {"pass": True, "output": "测试输出"}

    hooks.call("pre_run", total_items=3, max_rounds=10)
    hooks.call("pre_round", round_n=1, max_rounds=10, passed=0, failed=0, total=3)
    hooks.call("pre_verify", item=test_item, round_n=1)
    hooks.call("post_verify", item=test_item, result=test_result, round_n=1)
    hooks.call("on_pass", item=test_item, result=test_result, round_n=1)
    hooks.call("on_fail", item=test_item, result=test_result, round_n=1)
    hooks.call("post_round", round_n=1, max_rounds=10, passed=1, failed=0, total=3, all_pass=True)
    hooks.call("post_run", total_rounds=1, max_rounds=10, all_pass=True,
               passed=["AC-TEST"], failed=[])
    print("\n✅ 所有 hook 点已触发")


def cmd_hooks_install():
    """Create a hooks/ directory skeleton with sample scripts."""
    HOOKS_DIR.mkdir(exist_ok=True)
    for name in HOOK_NAMES:
        script = HOOKS_DIR / name
        if not script.exists():
            script.write_text(f"""#!/bin/sh
# Loop Runner Hook: {name}
# 环境变量: ITEM_ID, ITEM_DESC, ROUND, MAX_ROUNDS, PASSED, FAILED, TOTAL, ALL_PASS
echo "[{name}] Round $ROUND — $ITEM_ID"
""")
            os.chmod(script, 0o755)
    print(f"✅ hooks/ 目录已创建 ({len(HOOK_NAMES)} 个模板脚本)")
    print(f"   路径: {HOOKS_DIR}/")


# ═══════════════════════════════════════════════════════════════════
# Status Display
# ═══════════════════════════════════════════════════════════════════

def print_status():
    state = load_state()
    print(f"Round: {state['total_rounds']}/{state['max_rounds']}")
    print(f"Passed: {len(state['passed'])}")
    print(f"Failed: {len(state['failed'])}")
    if state["passed"]:
        print(f"Passed IDs: {state['passed']}")
    if state["failed"]:
        print(f"Failed IDs: {state['failed']}")


# ═══════════════════════════════════════════════════════════════════
# CLI Entry
# ═══════════════════════════════════════════════════════════════════

def main():
    if len(sys.argv) < 2:
        print("""Loop Runner — BUILD → VERIFY → EVALUATE + Hooks

Commands:
  run       [acceptance.md] [--max N] [--hooks path] [--no-hooks]
  verify    [acceptance.md] [--max N] [--hooks path] [--no-hooks]
  status
  reset
  hooks     <list|test|install>
""")
        sys.exit(1)

    cmd = sys.argv[1]
    args = sys.argv[2:]

    def _arg(val, default=""):
        try:
            return args[args.index(val) + 1]
        except (ValueError, IndexError):
            return default

    acc = next((a for a in args if a.endswith(".md")), str(ACCEP_DEFAULT))
    max_r = _arg("--max", "10")
    max_r = int(max_r)

    # Parse hook flags
    hooks_path = _arg("--hooks")
    no_hooks = "--no-hooks" in args
    hooks = HookManager(hooks_path=hooks_path, disabled=no_hooks)

    if cmd == "run":
        ok = cmd_run(acc, max_r, hooks=hooks)
        sys.exit(0 if ok else 1)
    elif cmd == "verify":
        ok = cmd_verify(acc, max_rounds=int(max_r), hooks=hooks)
        sys.exit(0 if ok else 1)
    elif cmd == "status":
        cmd_status()
    elif cmd == "reset":
        reset_state()
    elif cmd == "hooks":
        if len(args) < 1:
            cmd_hooks_list()
        elif args[0] == "list":
            cmd_hooks_list()
        elif args[0] == "test":
            cmd_hooks_test(hooks)
        elif args[0] == "install":
            cmd_hooks_install()
        else:
            print(f"Unknown hook subcommand: {args[0]}")
            print("  Available: list, test, install")
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()