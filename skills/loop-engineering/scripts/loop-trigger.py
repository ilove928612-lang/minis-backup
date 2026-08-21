#!/usr/bin/env python3
"""Manual loop trigger — v2.

Usage:
  python3 loop-trigger.py "message"
  python3 loop-trigger.py --from-file /path/to/msg.txt
"""
import json, sys, subprocess

HOOKS_PY = "/var/minis/skills/loop-engineering/hooks/python/hooks.py"

def run_loop(message):
    try:
        r1 = subprocess.run(
            [sys.executable, HOOKS_PY, "classify-intent"],
            input=json.dumps({"message": message}, ensure_ascii=False),
            capture_output=True, text=True, timeout=10
        )
        r2 = subprocess.run(
            [sys.executable, HOOKS_PY, "run-loop"],
            input=json.dumps({"message": message}, ensure_ascii=False),
            capture_output=True, text=True, timeout=10
        )

        parts = []
        try:
            cls = json.loads(r1.stdout)
            if cls.get("ok"):
                parts.append(f"[Risk Tier] {cls.get('tier','?')} ({cls.get('tier_description','')})")
                parts.append(f"[Intent Type] {cls.get('primary_intent','')} tags=[{', '.join(cls.get('tags',[]))}]")
                parts.append(f"[Confidence] {cls.get('confidence','')}")
        except:
            parts.append(f"[classify error] {r1.stderr}")

        try:
            lp = json.loads(r2.stdout)
            if lp.get("ok") and lp.get("guidance"):
                parts.extend(lp["guidance"])
        except:
            parts.append(f"[loop error] {r2.stderr}")

        print("\n".join(parts))
    except subprocess.TimeoutExpired:
        print("[Error] timeout")
    except Exception as e:
        print(f"[Error] {e}")

if __name__ == "__main__":
    # Support --from-file for shell-safe message passing
    if len(sys.argv) >= 2 and sys.argv[1] == "--from-file":
        fpath = sys.argv[2]
        with open(fpath, "r", encoding="utf-8") as f:
            msg = f.read().strip()
        run_loop(msg)
    elif len(sys.argv) >= 2:
        run_loop(sys.argv[1])
    else:
        print("Usage: python3 loop-trigger.py \"message\" or python3 loop-trigger.py --from-file /path")
        sys.exit(1)
