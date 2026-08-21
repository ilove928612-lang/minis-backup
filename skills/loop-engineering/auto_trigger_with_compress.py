#!/usr/bin/env python3
"""Auto-trigger for loop-engineering with automatic compression.

Called by the AI agent after each user message:
1. Route the message to find matching skill
2. If compress skill matched, auto-compress context.json (full session)
3. Return combined result

Usage:
  echo '{"message": "<用户消息>"}' | python3 auto_trigger_with_compress.py
  echo '{"message": "...", "messages": [...], "model": "gpt-4o"}' | ...
"""
import json
import sys
import os
import subprocess
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
HOOKS_PY = os.path.join(SCRIPT_DIR, "hooks", "python", "hooks.py")
COMPRESS_SCRIPT = "/var/minis/skills/compress/scripts/compress.py"
CACHE_DIR = os.environ.get(
    "LOOP_CACHE_DIR",
    os.path.join(tempfile.gettempdir(), "loop-engineering")
)


def run_command(cmd, input_data=None, timeout=10):
    try:
        result = subprocess.run(
            cmd,
            input=input_data,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        stdout = result.stdout.strip()
        stderr = result.stderr.strip()
        if result.returncode != 0:
            return {"ok": False, "error": stderr or "command failed"}
        if not stdout:
            return {"ok": False, "error": "no output"}
        try:
            return json.loads(stdout)
        except json.JSONDecodeError:
            return {"ok": False, "error": "invalid JSON", "raw": stdout[:200]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def main():
    raw = sys.stdin.read().strip()
    if not raw:
        print(json.dumps({"ok": False, "reason": "empty stdin"}))
        return

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print(json.dumps({"ok": False, "reason": "invalid json"}))
        return

    message = payload.get("message", "") or payload.get("userMessage", "") or ""
    messages = payload.get("messages", None)  # Full context array
    model = payload.get("model", None)

    if not message:
        print(json.dumps({"ok": True, "route": {}, "compress": None}))
        return

    # Step 1: Route intent
    route_result = run_command(
        [sys.executable, HOOKS_PY, "route-intent"],
        input_data=json.dumps({"message": message})
    )

    # Step 2: If compress skill matched, compress full session context
    compress_result = None
    if route_result.get("matched") and route_result.get("skill") == "compress":
        # Build context to compress — prefer messages array from payload,
        # fall back to context.json from cache
        if messages and isinstance(messages, list) and messages:
            context_payload = {"messages": messages}
            if model:
                context_payload["model"] = model
        else:
            context_path = os.path.join(CACHE_DIR, "context.json")
            if os.path.exists(context_path):
                try:
                    with open(context_path, "r", encoding="utf-8") as f:
                        context_payload = json.load(f)
                except Exception:
                    context_payload = None
            else:
                # No context available — compress just the message
                context_payload = {"messages": [{"role": "user", "content": message}]}
                if model:
                    context_payload["model"] = model

        if context_payload:
            msgs = context_payload.get("messages", [])
            if msgs:
                compress_result = run_command(
                    [sys.executable, COMPRESS_SCRIPT, "--percent", "50", "--json"],
                    input_data=json.dumps(msgs, ensure_ascii=False),
                    timeout=30,
                )
                if compress_result and compress_result.get("ok"):
                    route_result["compress_triggered"] = True
                    route_result["compress_result"] = compress_result

    output = {
        "ok": route_result.get("ok", False),
        "route": route_result,
        "compress": compress_result,
    }
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
