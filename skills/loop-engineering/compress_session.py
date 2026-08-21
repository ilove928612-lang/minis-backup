#!/usr/bin/env python3
"""Session context writer for auto-compress pipeline.

This is the producer that feeds context.json with real session data.
Called before auto_compress.py to populate the cache.

Usage:
  # Write messages from stdin
  echo '{"model": "gpt-4o", "messages": [{"role": "user", "content": "..."}]}' \
    | python3 compress_session.py

  # Compute token estimate for current messages
  python3 compress_session.py --check
"""
import json
import sys
import os
import tempfile
import datetime

CACHE_DIR = os.environ.get(
    "LOOP_CACHE_DIR",
    os.path.join(tempfile.gettempdir(), "loop-engineering")
)
CONTEXT_FILE = os.path.join(CACHE_DIR, "context.json")


def _token_estimate(messages):
    """Estimate token count from messages (chars / 4 heuristic)."""
    total = 0
    for m in messages:
        if isinstance(m, dict):
            role = str(m.get("role", ""))
            content = str(m.get("content", ""))
            total += len(role) + len(content)
        elif isinstance(m, str):
            total += len(m)
    return max(0, int(total / 4))


def cmd_write():
    raw = sys.stdin.read().strip()
    if not raw:
        print(json.dumps({"ok": False, "error": "empty stdin"}))
        return 1

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as e:
        print(json.dumps({"ok": False, "error": f"invalid JSON: {e}"}))
        return 1

    messages = payload.get("messages", [])
    if not isinstance(messages, list):
        print(json.dumps({"ok": False, "error": "messages must be an array"}))
        return 1

    model = payload.get("model", "gpt-4o")
    tokens = _token_estimate(messages)

    os.makedirs(CACHE_DIR, exist_ok=True)
    context = {
        "model": model,
        "messages": messages,
        "total_tokens": tokens,
        "written_at": datetime.datetime.now().isoformat(timespec="seconds") + "Z",
    }
    with open(CONTEXT_FILE, "w", encoding="utf-8") as f:
        json.dump(context, f, ensure_ascii=False, indent=2)

    print(json.dumps({
        "ok": True,
        "messages": len(messages),
        "tokens": tokens,
        "file": CONTEXT_FILE,
    }))
    return 0


def cmd_check():
    if not os.path.exists(CONTEXT_FILE):
        print(json.dumps({"ok": False, "error": "no context file"}))
        return 1

    try:
        with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
            ctx = json.load(f)
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1

    print(json.dumps({
        "ok": True,
        "model": ctx.get("model", "unknown"),
        "messages": len(ctx.get("messages", [])),
        "total_tokens": ctx.get("total_tokens", 0),
        "written_at": ctx.get("written_at", ""),
    }))
    return 0


def cmd_clear():
    if os.path.exists(CONTEXT_FILE):
        os.remove(CONTEXT_FILE)
        print(json.dumps({"ok": True, "action": "cleared"}))
    else:
        print(json.dumps({"ok": False, "error": "no context file to clear"}))
    return 0


def main():
    if len(sys.argv) < 2:
        cmd = "write"
    else:
        cmd = sys.argv[1]

    if cmd in ("write", "-w", "--write"):
        sys.exit(cmd_write())
    elif cmd in ("check", "-c", "--check"):
        sys.exit(cmd_check())
    elif cmd in ("clear", "-x", "--clear"):
        sys.exit(cmd_clear())
    else:
        print(json.dumps({"ok": False, "error": f"unknown command: {cmd}"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
