#!/usr/bin/env python3
"""Auto-trigger for loop-engineering.

Called by Minis agent after each user message to check if loop-engineering
should be applied based on keyword matching.
"""
import json
import sys
import os
import subprocess
import tempfile

HOOKS_PY = os.path.join(os.path.dirname(__file__), "hooks", "python", "hooks.py")
CACHE_DIR = os.environ.get(
    "LOOP_CACHE_DIR",
    os.path.join(tempfile.gettempdir(), "loop-engineering")
)


def route_intent(message: str) -> dict:
    """Route user message through loop-engineering keyword matcher."""
    try:
        result = subprocess.run(
            [sys.executable, HOOKS_PY, "route-intent"],
            input=json.dumps({"message": message}),
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout.strip())
    except Exception as e:
        return {"ok": False, "error": str(e)}
    return {"ok": False, "error": "no output"}


def get_intent() -> dict:
    """Get stored intent from cache."""
    intent_path = os.path.join(CACHE_DIR, "intent.json")
    if os.path.exists(intent_path):
        try:
            with open(intent_path) as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def main():
    if len(sys.argv) < 2:
        print(json.dumps({
            "ok": False,
            "reason": "usage: auto_trigger.py route-intent|get-intent <message>"
        }))
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "route-intent":
        message = sys.argv[2] if len(sys.argv) > 2 else ""
        result = route_intent(message)
        print(json.dumps(result, ensure_ascii=False))

    elif cmd == "get-intent":
        intent = get_intent()
        print(json.dumps(intent, ensure_ascii=False))

    elif cmd == "quick-check":
        # Quick one-liner: just output skill name or empty
        message = sys.argv[2] if len(sys.argv) > 2 else ""
        result = route_intent(message)
        if result.get("matched"):
            print(result.get("skill", ""))
        else:
            print("")
    else:
        print(json.dumps({"ok": False, "reason": f"unknown command: {cmd}"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
