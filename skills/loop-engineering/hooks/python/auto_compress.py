#!/usr/bin/env python3
"""Compress context messages for loop-engineering."""
import json
import sys
import os

# Read from stdin
raw = sys.stdin.read().strip()
if not raw:
    print(json.dumps({"ok": False, "error": "empty input"}))
    sys.exit(1)

try:
    context = json.loads(raw)
except json.JSONDecodeError:
    print(json.dumps({"ok": False, "error": "invalid JSON"}))
    sys.exit(1)

# Check if compression needed
total_tokens = context.get("total_tokens", 0)
max_tokens = context.get("max_tokens", 128000)
threshold = int(max_tokens * 0.7)

if total_tokens < threshold:
    print(json.dumps({
        "ok": True,
        "needs_compress": False,
        "tokens": total_tokens,
        "threshold": threshold,
    }))
    sys.exit(0)

# Extract messages and compress
messages = context.get("messages", [])
if not messages:
    print(json.dumps({"ok": False, "error": "no messages"}))
    sys.exit(1)

# Combine messages into single text
input_text = json.dumps(messages, ensure_ascii=False)

# Run compress script
compress_script = "/var/minis/skills/compress/scripts/compress.py"
if not os.path.exists(compress_script):
    print(json.dumps({"ok": False, "error": "compress script not found"}))
    sys.exit(1)

import subprocess
result = subprocess.run(
    [sys.executable, compress_script, "--percent", "50", "--json"],
    input=input_text,
    capture_output=True,
    text=True,
    timeout=30,
)

if result.returncode == 0:
    try:
        compressed = json.loads(result.stdout)
        if compressed.get("ok"):
            # Update context
            context["messages"] = compressed.get("compressed", messages)
            context["total_tokens"] = max(0, int(len(json.dumps(context["messages"])) / 4))

            print(json.dumps({
                "ok": True,
                "needs_compress": False,
                "tokens_before": total_tokens,
                "tokens_after": context["total_tokens"],
                "method": compressed.get("method"),
                "ratio": compressed.get("compression_ratio"),
            }))
            sys.exit(0)
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        sys.exit(1)

print(json.dumps({"ok": False, "error": "compression failed"}))
