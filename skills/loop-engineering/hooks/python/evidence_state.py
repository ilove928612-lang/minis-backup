#!/usr/bin/env python3
"""Persistent evidence state — survives across process boundaries.

v2 writes to ~/.codex/evidence/evidence.jsonl. Minis processes are
ephemeral (each Node hook spawns a fresh Python exec), so we use a
JSON state file that is loaded → mutated → saved on every operation.

State file: <cache_dir>/evidence.json
"""
import json
import os
import time
from typing import Any, Dict, List, Optional


def _state_path(cache_dir: str) -> str:
    return os.path.join(cache_dir, "evidence.json")


def load_state(cache_dir: str) -> Dict[str, Any]:
    """Load persisted evidence state. Returns default if file missing."""
    p = _state_path(cache_dir)
    if os.path.exists(p):
        try:
            with open(p, "r") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return {
        "verified": {},
        "unverified": {},
        "stale_reads": [],
        "turn": 0,
        "history": [],
    }


def save_state(cache_dir: str, state: Dict[str, Any]) -> bool:
    """Persist evidence state to disk."""
    p = _state_path(cache_dir)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        return True
    except OSError:
        return False


def apply_evidence_op(state: Dict[str, Any], op: str, tool: str, path: str,
                      success: bool = True) -> Dict[str, Any]:
    """Apply a single evidence operation to state. Returns new state."""
    if op == "write":
        return _do_write(state, tool, path, success)
    elif op == "read":
        return _do_read(state, tool, path)
    elif op == "new-turn":
        return _do_new_turn(state)
    return state


def _sig(tool: str, path: str) -> str:
    return f"{tool}:{path}"


def _do_write(state: Dict[str, Any], tool: str, path: str,
              success: bool) -> Dict[str, Any]:
    """Record a write — invalidate reads of same path, add to unverified."""
    verified = state.setdefault("verified", {})
    unverified = state.setdefault("unverified", {})
    stale = set(state.get("stale_reads", []))
    ts = time.time()

    # Invalidate verified reads that match this path (EXACT match only)
    paths_to_remove = []
    for sig, entry in list(verified.items()):
        sig_path = sig.split(":", 1)[-1] if ":" in sig else sig
        if sig_path == path:
            paths_to_remove.append(sig)
            stale.add(sig_path or path)

    for sig in paths_to_remove:
        del verified[sig]

    # Remove unverified entries for same path (EXACT match only)
    unverified_to_remove = [
        s for s in unverified
        if s.split(":", 1)[-1] == path
    ]
    for s in unverified_to_remove:
        del unverified[s]

    # Only failed writes remain unverified; successful writes go to verified
    if not success:
        sig = _sig(tool, path)
        unverified[sig] = {
            "state": "UNVERIFIED",
            "success": False,
            "timestamp": ts,
        }
    else:
        sig = _sig(tool, path)
        verified[sig] = {
            "state": "VERIFIED",
            "success": True,
            "timestamp": ts,
        }

    # Append to history
    state.setdefault("history", []).append({
        "ts": ts,
        "op": "write",
        "tool": tool,
        "path": path,
        "success": success,
    })

    state["stale_reads"] = sorted(stale)
    return state


def _do_read(state: Dict[str, Any], tool: str, path: str) -> Dict[str, Any]:
    """Record a read — mark verified, clear stale for this path."""
    verified = state.setdefault("verified", {})
    unverified = state.setdefault("unverified", {})
    stale = set(state.get("stale_reads", []))
    ts = time.time()
    sig = _sig(tool, path)

    stale.discard(path)
    verified[sig] = {
        "state": "VERIFIED",
        "timestamp": ts,
    }

    # A read also verifies any pending write of the same path
    to_clear = [
        s for s in unverified
        if s.split(":", 1)[-1] == path
    ]
    for s in to_clear:
        del unverified[s]

    state.setdefault("history", []).append({
        "ts": ts,
        "op": "read",
        "tool": tool,
        "path": path,
    })

    state["stale_reads"] = sorted(stale)
    return state


def _do_new_turn(state: Dict[str, Any]) -> Dict[str, Any]:
    state["turn"] = state.get("turn", 0) + 1
    state["verified"] = {}
    state["unverified"] = {}
    state["stale_reads"] = []
    state.setdefault("history", []).append({
        "ts": time.time(),
        "op": "new-turn",
        "turn": state["turn"],
    })
    return state


def get_evidence_summary(state: Dict[str, Any]) -> Dict[str, Any]:
    """Return a summary for injecting into model context."""
    verified = state.get("verified", {})
    unverified = state.get("unverified", {})
    stale = state.get("stale_reads", [])
    history = state.get("history", [])
    recent = history[-10:]

    parts = []
    if verified:
        parts.append(f"已验证 {len(verified)} 个操作")
    if unverified:
        parts.append(f"待验证 {len(unverified)} 个操作")
    if stale:
        parts.append(f"过期路径 {len(stale)} 个")
    if parts:
        return {
            "has_evidence": True,
            "verified_count": len(verified),
            "unverified_count": len(unverified),
            "stale_count": len(stale),
            "recent_ops": [
                f"{op.get('op','?')} {op.get('tool','?')} {op.get('path','')}"
                for op in recent
                if op.get("path")
            ][:5],
            "context_text": "[Evidence State] " + " | ".join(parts),
        }
    return {
        "has_evidence": False,
        "verified_count": 0,
        "unverified_count": 0,
        "stale_count": 0,
        "recent_ops": [],
        "context_text": "",
    }
