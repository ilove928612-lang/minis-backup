#!/usr/bin/env python3
"""Check if a message should trigger context compression.

Usage:
  echo '{"message":"..."}' | python3 check_compress_trigger.py
  python3 check_compress_trigger.py --message "压缩对话上下文"

Returns JSON: {"ok": true, "triggered": bool, "reason": str}
"""
import json
import sys

# Keywords aligned with route-intent's compress skill matching
COMPRESS_KEYWORDS = ["压缩", "摘要", "总结", "提炼", "收敛", "compress", "summary", "context"]


def check_trigger(message: str) -> dict:
    """Check whether a message contains compression trigger keywords."""
    for kw in COMPRESS_KEYWORDS:
        if kw in message:
            return {
                "ok": True,
                "triggered": True,
                "keyword": kw,
            }
    return {
        "ok": True,
        "triggered": False,
        "reason": "no compress keywords",
    }


def main():
    # Support both --message flag and stdin JSON
    message = ""
    if "--message" in sys.argv:
        idx = sys.argv.index("--message")
        if idx + 1 < len(sys.argv):
            message = sys.argv[idx + 1]
    elif not sys.stdin.isatty():
        raw = sys.stdin.read().strip()
        if raw:
            try:
                payload = json.loads(raw)
                message = payload.get("message", payload.get("prompt", ""))
            except json.JSONDecodeError:
                print(json.dumps({"ok": False, "error": "invalid JSON"}))
                sys.exit(1)

    if not message:
        print(json.dumps({"ok": False, "error": "no message provided"}))
        sys.exit(1)

    result = check_trigger(message)
    print(json.dumps(result))
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()