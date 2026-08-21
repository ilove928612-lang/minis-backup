#!/usr/bin/env python3
"""Minis hook CLI — loop-engineering

Usage:
  python3 hooks.py extract-intent           (reads JSON from stdin)
  python3 hooks.py record-write --path <p> --op <op> [--success]
  python3 hooks.py record-read --path <p> --op <op>
  python3 hooks.py verify-evidence          (reads JSON array from stdin)
  python3 hooks.py evidence-summary
  python3 hooks.py new-turn
  python3 hooks.py flush
  python3 hooks.py get-intent
"""
import json, sys, os, tempfile, datetime

# Resolve skill root so imports work regardless of cwd
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
HOOKS_DIR = os.path.dirname(SCRIPT_DIR)
SKILL_DIR = os.path.dirname(HOOKS_DIR)
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from evidence_state import (
    load_state, save_state, apply_evidence_op, get_evidence_summary
)
from agent.intent_layer import extract_intent as _intent_extract, classify_intent as _classify_intent
from agent.three_layer_loop import _match_route as _route_match


def _read_cache(cache_dir):
    path = os.path.join(cache_dir, "intent.json")
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _write_cache(cache_dir, data):
    path = os.path.join(cache_dir, "intent.json")
    os.makedirs(cache_dir, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def cmd_extract_intent(cache_dir):
    raw = sys.stdin.read().strip()
    if not raw:
        print(json.dumps({"ok": False, "reason": "empty stdin"}))
        return
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print(json.dumps({"ok": False, "reason": "invalid json"}))
        return
    msg = payload.get("message", "") or payload.get("userMessage", "") or ""
    if not msg or len(msg.strip()) < 3:
        print(json.dumps({"ok": True, "intent": "", "boundary": ""}))
        return

    # Start a new turn for evidence tracking
    state = load_state(cache_dir)
    state = apply_evidence_op(state, "new-turn", "", "")
    save_state(cache_dir, state)

    cache = _read_cache(cache_dir)
    prior_boundary = cache.get("boundary", "")
    intent = _intent_extract(msg) or ""
    _write_cache(cache_dir, {
        "intent": intent,
        "boundary": prior_boundary,
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds") + "Z",
        "turn_count": (cache.get("turn_count") or 0) + 1,
    })
    print(json.dumps({"ok": True, "intent": intent, "boundary": prior_boundary}))


def cmd_record_write(cache_dir, op_path, op, success_str):
    state = load_state(cache_dir)
    success = (success_str == "1")
    state = apply_evidence_op(state, "write", op, op_path, success)
    save_state(cache_dir, state)
    summary = get_evidence_summary(state)
    print(json.dumps({
        "ok": True,
        "unverified": summary["unverified_count"],
        "verified": summary["verified_count"],
    }))


def cmd_record_read(cache_dir, op_path, op):
    state = load_state(cache_dir)
    state = apply_evidence_op(state, "read", op or "hook", op_path)
    save_state(cache_dir, state)
    summary = get_evidence_summary(state)
    print(json.dumps({
        "ok": True,
        "unverified": summary["unverified_count"],
        "verified": summary["verified_count"],
    }))


def cmd_verify_evidence(cache_dir):
    raw = sys.stdin.read().strip()
    if not raw:
        print(json.dumps({"ok": False, "reason": "empty stdin"}))
        return
    try:
        calls = json.loads(raw)
    except json.JSONDecodeError:
        print(json.dumps({"ok": False, "reason": "invalid json"}))
        return

    state = load_state(cache_dir)
    verdicts = []
    for call in calls:
        tool = call.get("tool") or call.get("name") or "unknown"
        path = call.get("path", "")
        success = call.get("success", True)
        op = "write" if not success or call.get("is_write", True) else "read"
        state = apply_evidence_op(state, op, tool, path, success)
        verdicts.append({"tool": tool, "path": path, "action": "ok"})

    save_state(cache_dir, state)
    print(json.dumps({"ok": True, "verdicts": verdicts}))


def cmd_evidence_summary(cache_dir):
    state = load_state(cache_dir)
    summary = get_evidence_summary(state)
    print(json.dumps({"ok": True, **summary}))


def cmd_new_turn(cache_dir):
    state = load_state(cache_dir)
    state = apply_evidence_op(state, "new-turn", "", "")
    save_state(cache_dir, state)
    print(json.dumps({"ok": True, "turn": state["turn"]}))


def cmd_flush(cache_dir):
    log_path = os.path.join(cache_dir, "audit.log")
    os.makedirs(cache_dir, exist_ok=True)
    from datetime import datetime
    timestamp = datetime.now().isoformat()
    with open(log_path, "a") as f:
        f.write(f"[flush] {timestamp}\n")
    # Also save evidence state as part of flush (idempotent)
    state = load_state(cache_dir)
    save_state(cache_dir, state)
    print(json.dumps({"ok": True}))


def cmd_save_all(cache_dir):
    from datetime import datetime
    """Save evidence state + intent cache atomically for resume support."""
    # Save evidence state
    state = load_state(cache_dir)
    save_state(cache_dir, state)

    # Read intent cache and ensure it's persisted
    cache_path = os.path.join(cache_dir, "intent.json")
    intent_data = {}
    if os.path.exists(cache_path):
        try:
            with open(cache_path, "r") as f:
                intent_data = json.load(f)
        except Exception:
            intent_data = {}
    # Write intent back to ensure it's persisted (even if empty)
    try:
        with open(cache_path, "w") as f:
            json.dump(intent_data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

    # Append stop marker to audit log
    log_path = os.path.join(cache_dir, "audit.log")
    os.makedirs(cache_dir, exist_ok=True)
    with open(log_path, "a") as f:
        f.write(f"[save-all] {datetime.now().isoformat()}\n")

    print(json.dumps({
        "ok": True,
        "evidence_verified": len(state.get("verified", {})),
        "evidence_unverified": len(state.get("unverified", {})),
        "intent": intent_data.get("intent", ""),
    }))


def cmd_get_intent(cache_dir):
    print(json.dumps(_read_cache(cache_dir)))


def cmd_classify_intent(cache_dir):
    raw = sys.stdin.read().strip()
    if not raw:
        print(json.dumps({"ok": False, "reason": "empty stdin"}))
        return
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print(json.dumps({"ok": False, "reason": "invalid json"}))
        return
    msg = payload.get("message", "") or payload.get("userMessage", "") or payload.get("prompt", "") or ""
    result = _classify_intent(msg)
    print(json.dumps({"ok": True, **result}))


def cmd_route_intent(cache_dir):
    """Match user message against three-layer loop route keywords.

    Returns the matched skill/action or null if no route matches.
    This is the bridge that makes loop-engineering auto-trigger on
    keyword detection in user messages.
    """
    raw = sys.stdin.read().strip()
    if not raw:
        print(json.dumps({"ok": False, "reason": "empty stdin"}))
        return
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print(json.dumps({"ok": False, "reason": "invalid json"}))
        return
    msg = payload.get("message", "") or payload.get("userMessage", "") or payload.get("prompt", "") or ""
    route = _route_match(msg)

    result = {
        "ok": True,
        "matched": bool(route),
        "skill": route.get("skill") if route else None,
        "action": route.get("action") if route else None,
        "keywords": list(route.get("keywords", [])) if route else [],
    }

    # Auto-compress if context is getting long
    if result["matched"] and result["skill"] == "compress":
        try:
            import subprocess
            # Pass stdin empty so cmd_compress_context reads from context.json
            compress_result = subprocess.run(
                [sys.executable, __file__, "compress-context"],
                input="",
                capture_output=True,
                text=True,
                timeout=30,
            )
            if compress_result.returncode == 0 and compress_result.stdout.strip():
                try:
                    compress_out = json.loads(compress_result.stdout.strip())
                    if compress_out.get("ok"):
                        result["compress_triggered"] = True
                        result["compress_result"] = compress_out
                except json.JSONDecodeError:
                    pass
        except Exception:
            pass

    print(json.dumps(result))


def cmd_run_loop(cache_dir):
    """Run the full three-layer loop pipeline on every user message.

    Always executes — no keyword gate. Returns guidance lines for injection.
    """
    raw = sys.stdin.read().strip()
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print(json.dumps({"ok": True, "guidance": []}))
        return
    msg = payload.get("message", "") or payload.get("userMessage", "") or ""
    if not msg:
        print(json.dumps({"ok": True, "guidance": []}))
        return

    try:
        from agent.three_layer_loop import ThreeLayerLoop
        loop = ThreeLayerLoop()
        result = loop.execute(msg)
        guidance_lines = []
        layers = result.get("layers", {}) or {}
        routing = layers.get("routing", {}) or {}
        execution = layers.get("execution", {}) or {}
        intent = layers.get("intent", {}) or {}

        if intent.get("text"):
            guidance_lines.append(f"[Intent] {intent['text']}")
        if intent.get("correction"):
            guidance_lines.append(f"[Enforce] {intent['correction']}")
        if routing.get("matched_route"):
            guidance_lines.append(
                f"[Route] skill={routing.get('skill')} action={routing.get('action')} keywords={routing.get('keywords')}"
            )
        if execution.get("act_guidance"):
            guidance_lines.append(f"[ACT] {execution['act_guidance']}")
        if execution.get("grounding"):
            guidance_lines.append(f"[Grounding] {execution['grounding']}")
        if execution.get("evidence_status"):
            guidance_lines.append(f"[Evidence] {execution['evidence_status']}")
        parallel_safe = execution.get("parallel_safe")
        if parallel_safe is False:
            guidance_lines.append("[Parallel] NOT safe — sequential only")
        elif parallel_safe is True:
            guidance_lines.append("[Parallel] safe")

        # 添加 matched 和 skill 字段用于 compress 触发检查
        result_data = {
            "ok": True,
            "guidance": guidance_lines,
            "matched": bool(routing.get("matched_route")),
            "skill": routing.get("skill"),
        }
        print(json.dumps(result_data, ensure_ascii=False))
    except Exception:
        print(json.dumps({"ok": True, "guidance": [], "matched": False, "skill": None}))


def cmd_compress_context(cache_dir):
    """Auto-compress context when it gets too long."""
    import subprocess

    # Read context from cache or get from stdin
    raw = sys.stdin.read().strip()

    # Try to read context from file
    context_path = os.path.join(cache_dir, "context.json")
    if os.path.exists(context_path) and not raw:
        with open(context_path, "r") as f:
            context = json.load(f)
    elif raw:
        try:
            context = json.loads(raw)
        except json.JSONDecodeError:
            print(json.dumps({"ok": False, "error": "invalid JSON input"}))
            return
    else:
        print(json.dumps({"ok": False, "error": "no context provided"}))
        return

    # Check context size
    total_tokens = context.get("total_tokens", 0)
    max_tokens = context.get("max_tokens", 128000)
    threshold = int(max_tokens * 0.7)  # Compress at 70%

    result = {
        "ok": True,
        "needs_compress": total_tokens >= threshold,
        "tokens": total_tokens,
        "threshold": threshold,
    }

    if total_tokens < threshold:
        print(json.dumps(result))
        return

    # Need to compress - update result before proceeding
    result["needs_compress"] = True

    # Get messages to compress
    messages = context.get("messages", [])
    if not messages:
        print(json.dumps({"ok": False, "error": "no messages to compress"}))
        return

    # Convert messages to text for compression
    input_text = json.dumps(messages, ensure_ascii=False)

    # Resolve compress script path
    compress_script = "/var/minis/skills/compress/scripts/compress.py"
    if not os.path.exists(compress_script):
        compress_script = os.path.normpath(
            os.path.join(SKILL_DIR, "..", "compress", "scripts", "compress.py")
        )
    if not os.path.exists(compress_script):
        print(json.dumps({"ok": False, "error": "compress script not found"}))
        return
    try:
        result = subprocess.run(
            [sys.executable, compress_script, "--percent", "50", "--json"],
            input=input_text,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            compressed = json.loads(result.stdout)
            if compressed.get("ok"):
                context["messages"] = compressed.get("compressed", messages)
                ctx_text = json.dumps(context["messages"], ensure_ascii=False)
                context["total_tokens"] = max(0, int(len(ctx_text) / 4))
                
                # === 关键修复: 保存意图状态 ===
                intent_path = os.path.join(cache_dir, "intent.json")
                saved_intent = {}
                if os.path.exists(intent_path):
                    with open(intent_path, "r") as f:
                        saved_intent = json.load(f)
                
                with open(context_path, "w") as f:
                    json.dump(context, f, ensure_ascii=False)
                
                print(json.dumps({
                    "ok": True,
                    "needs_compress": False,
                    "tokens_before": total_tokens,
                    "tokens_after": context["total_tokens"],
                    "method": compressed.get("method"),
                    "ratio": compressed.get("compression_ratio"),
                    "saved_intent": saved_intent.get("intent", ""),
                    "saved_boundary": saved_intent.get("boundary", ""),
                }))
                return
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return
    print(json.dumps({"ok": False, "error": "compression failed"}))

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "reason": "no command"}), file=sys.stderr)
        sys.exit(1)
    cache_dir = os.environ.get(
        "LOOP_CACHE_DIR",
        os.path.join(tempfile.gettempdir(), "loop-engineering")
    )
    cmd = sys.argv[1]
    if cmd == "extract-intent":
        cmd_extract_intent(cache_dir)
    elif cmd == "record-write":
        idx = sys.argv.index("--path") if "--path" in sys.argv else -1
        path_val = sys.argv[idx + 1] if idx >= 0 and idx + 1 < len(sys.argv) else ""
        op_val = ""
        if "--op" in sys.argv:
            oi = sys.argv.index("--op")
            op_val = sys.argv[oi + 1] if oi + 1 < len(sys.argv) else ""
        success = "1" if "--success" in sys.argv else "0"
        cmd_record_write(cache_dir, path_val, op_val, success)
    elif cmd == "record-read":
        idx = sys.argv.index("--path") if "--path" in sys.argv else -1
        path_val = sys.argv[idx + 1] if idx >= 0 and idx + 1 < len(sys.argv) else ""
        op_val = ""
        if "--op" in sys.argv:
            oi = sys.argv.index("--op")
            op_val = sys.argv[oi + 1] if oi + 1 < len(sys.argv) else ""
        cmd_record_read(cache_dir, path_val, op_val)
    elif cmd == "verify-evidence":
        cmd_verify_evidence(cache_dir)
    elif cmd == "evidence-summary":
        cmd_evidence_summary(cache_dir)
    elif cmd == "new-turn":
        cmd_new_turn(cache_dir)
    elif cmd == "flush":
        cmd_flush(cache_dir)
    elif cmd == "get-intent":
        cmd_get_intent(cache_dir)
    elif cmd == "classify-intent":
        cmd_classify_intent(cache_dir)
    elif cmd == "route-intent":
        cmd_route_intent(cache_dir)
    elif cmd == "compress-context":
        cmd_compress_context(cache_dir)
    elif cmd == "run-loop":
        cmd_run_loop(cache_dir)
    elif cmd == "save-all":
        cmd_save_all(cache_dir)
    else:
        print(json.dumps({"ok": False, "reason": f"unknown command: {cmd}"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
