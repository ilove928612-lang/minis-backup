#!/usr/bin/env python3
"""Auto-compress context when exceeding model context window.

Detects current context size vs model limit, compresses only when needed.

Usage:
  echo '{"current_tokens": N, "model": "gpt-4o"}' | python3 auto_compress.py
  python3 auto_compress.py --context-file context.json
  python3 auto_compress.py --auto  # 自动读取缓存
"""
import json
import sys
import os
import subprocess
import argparse
import tempfile

COMPRESS_SCRIPT = os.path.join(os.path.dirname(__file__), "..", "compress", "scripts", "compress.py")
CACHE_DIR = os.environ.get("LOOP_CACHE_DIR", os.path.join(tempfile.gettempdir(), "loop-engineering"))

# Model context windows (tokens)
MODEL_CONTEXTS = {
    "gpt-4o": 128000,
    "gpt-4o-mini": 128000,
    "gpt-4-turbo": 128000,
    "claude-3-opus": 200000,
    "claude-3-5-sonnet": 200000,
    "claude-3-haiku": 200000,
    "deepseek-v4": 128000,
    "deepseek-chat": 64000,
    "default": 128000,
}

# Compression threshold (compress when exceeding this % of context)
COMPRESSION_THRESHOLD = 0.70


def get_context_size(context_data=None, force_recalculate=False):
    """Get current context size in tokens."""
    if context_data is None:
        context_data = {}

    # If force_recalculate, ignore stored value and recalculate
    if force_recalculate:
        messages = context_data.get("messages", [])
        if messages:
            total_chars = sum(len(json.dumps(m, ensure_ascii=False)) for m in messages)
            return int(total_chars / 4)
        return 0

    # If explicit total_tokens provided, use it (for initial check)
    if "total_tokens" in context_data:
        return context_data["total_tokens"]

    # Calculate from messages
    messages = context_data.get("messages", [])
    if messages:
        total_chars = sum(len(json.dumps(m, ensure_ascii=False)) for m in messages)
        return int(total_chars / 4)

    return 0


def get_model_context(model_name=None):
    """Get model context window size."""
    if model_name and model_name in MODEL_CONTEXTS:
        return MODEL_CONTEXTS[model_name]
    return MODEL_CONTEXTS["default"]


def check_compress_needed(current_tokens, model_name=None):
    """Check if compression is needed."""
    context_limit = get_model_context(model_name)
    threshold = int(context_limit * COMPRESSION_THRESHOLD)

    return {
        "current_tokens": current_tokens,
        "context_limit": context_limit,
        "threshold": threshold,
        "needs_compress": current_tokens >= threshold,
        "usage_percent": round(current_tokens / context_limit * 100, 1),
    }


def compress_messages(messages, percent=50):
    """Compress messages using compress script."""
    if not os.path.exists(COMPRESS_SCRIPT):
        return None, "compress script not found"

    try:
        input_text = json.dumps(messages, ensure_ascii=False)
        result = subprocess.run(
            [sys.executable, COMPRESS_SCRIPT, "--percent", str(percent), "--json"],
            input=input_text,
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout.strip()), None
        return None, result.stderr[:200] if result.stderr else "compression failed"
    except Exception as e:
        return None, str(e)


def load_context():
    """Load context from cache."""
    context_path = os.path.join(CACHE_DIR, "context.json")
    if os.path.exists(context_path):
        try:
            with open(context_path, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_context(context):
    """Save context to cache."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    context_path = os.path.join(CACHE_DIR, "context.json")
    with open(context_path, "w") as f:
        json.dump(context, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Auto-compress context")
    parser.add_argument("--input", "-i", help="JSON input with context")
    parser.add_argument("--context-file", "-f", help="Path to context JSON file")
    parser.add_argument("--auto", action="store_true", help="Auto-read from cache")
    parser.add_argument("--dry-run", action="store_true", help="Check only, don't compress")
    args = parser.parse_args()

    # Load context
    context = None
    if args.input:
        try:
            context = json.loads(args.input)
        except json.JSONDecodeError as e:
            print(json.dumps({"ok": False, "error": f"Invalid JSON: {e}"}))
            sys.exit(0)  # Exit 0 with error JSON for consistency
    elif args.context_file:
        try:
            with open(args.context_file, "r") as f:
                context = json.load(f)
        except Exception as e:
            print(json.dumps({"ok": False, "error": f"Cannot read file: {e}"}))
            sys.exit(1)
    elif args.auto:
        context = load_context()
    else:
        # Read from stdin
        raw = sys.stdin.read().strip()
        if raw:
            try:
                context = json.loads(raw)
            except json.JSONDecodeError as e:
                print(json.dumps({"ok": False, "error": f"Invalid JSON: {e}"}))
                sys.exit(0)
        else:
            context = load_context()

    if not context:
        context = {}

    # Get current state
    current_tokens = get_context_size(context)
    model_name = context.get("model") or os.environ.get("DSH_MODEL", "gpt-4o")

    # Check if compression needed
    check = check_compress_needed(current_tokens, model_name)

    result = {
        "ok": True,
        "model": model_name,
        "context_limit": check["context_limit"],
        "current_tokens": check["current_tokens"],
        "threshold": check["threshold"],
        "needs_compress": check["needs_compress"],
        "usage_percent": check["usage_percent"],
    }

    # If needs compression and not dry-run
    if check["needs_compress"] and not args.dry_run:
        messages = context.get("messages", [])
        if not messages:
            result["action"] = "no_messages"
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return

        compressed_result, error = compress_messages(messages)
        if error:
            result["action"] = "error"
            result["error"] = error
        else:
            # Update context
            compressed_text = compressed_result.get("compressed", "")
            if isinstance(compressed_text, list):
                context["messages"] = compressed_text
            else:
                try:
                    context["messages"] = json.loads(compressed_text)
                except:
                    context["messages"] = [{"role": "system", "content": compressed_text}]

            # Remove old token count and recalculate from compressed messages
            context.pop("total_tokens", None)
            context["total_tokens"] = get_context_size(context, force_recalculate=True)

            # Save updated context
            save_context(context)

            result["action"] = "compressed"
            result["tokens_before"] = check["current_tokens"]
            result["tokens_after"] = context["total_tokens"]
            result["compression_ratio"] = compressed_result.get("compression_ratio")
            result["method"] = compressed_result.get("method")
    else:
        result["action"] = "none" if not check["needs_compress"] else "dry_run"

    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
