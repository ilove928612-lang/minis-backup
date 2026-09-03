"""Three-layer loop: Intent -> Routing -> Execution guidance.

Layer 1 — Intent: Extract user intent, enforce against tool calls,
           derive ACT action-type guidance via LoopEngineering.
Layer 2 — Routing: Map intent type -> concrete action template / skill
           via a real (non-phantom) routing map.
Layer 3 — Execution: Merge loop-engineering guidance, grounding ledger,
           and evidence-tracker status into a single text block that
           the caller can inject into the model's messages.

All three layers feed into `layers` in the result dict, so the caller
(`run_agent.py`) actually receives actionable guidance instead of a
dead "success: true" signal.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from .evidence_tracker import EvidenceTracker
from .intent_layer import extract_intent
from .loop_engineering import LoopEngineering

logger = logging.getLogger(__name__)


# ── Layer 2: Routing map ──────────────────────────────────────────────
# Every skill name is one Hermes ships with; verify before adding.
# `action` is the LoopEngineering ACT action_type the router falls back to
# when no specific skill applies.
# ponytail: M1 fix — old skill names (debug/build/deploy/security/test/write/search)
# pointed at non-existent skills. Updated to real Hermes skill names.
_ROUTES: list[dict[str, Any]] = [
    {"keywords": ("fix", "bug", "error", "修复", "修好", "改正"),
     "skill": "debugging", "action": "edit_write"},
    {"keywords": ("debug", "debugging", "调试", "诊断", "排查"),
     "skill": "debugging", "action": "edit_write"},
    {"keywords": ("build", "compile", "构建", "编译"),
     "skill": None, "action": "run_command"},
    {"keywords": ("deploy", "deploying", "部署", "上线"),
     "skill": None, "action": "run_command"},
    {"keywords": ("security", "audit", "安全", "审计"),
     "skill": None, "action": "search_find"},
    {"keywords": ("test", "测试"),
     "skill": None, "action": "run_command"},
    {"keywords": ("write", "生成", "创建", "新建"),
     "skill": None, "action": "edit_write"},
    {"keywords": ("search", "查找", "搜索"),
     "skill": "anysearch", "action": "search_find"},
]


class ThreeLayerLoop:
    """Wires Intent -> Routing -> Execution guidance end-to-end."""

    def __init__(self):
        self.le = LoopEngineering()
        self.evidence = EvidenceTracker()

    def execute(self,
                user_message: str,
                tool_calls: Optional[list[dict]] = None,
                api_call_count: int = 0) -> dict[str, Any]:
        """Run the three-layer loop and return a structured result.

        Returns a dict with:
            success: bool
            intent: str or None
            layers:
                intent: {text, enforced, correction}
                routing: {matched_route, skill, action, keywords}
                execution: {act_guidance, grounding, evidence_status,
                            parallel_safe, can_parallel, classified_calls}
            error: str or None
        """
        if not user_message or not user_message.strip():
            return {
                "success": True,
                "intent": None,
                "layers": {},
                "error": None,
            }

        tool_calls = tool_calls or []

        # ── Layer 1: Intent ─────────────────────────────────────────
        intent_text = extract_intent(user_message)
        has_tools = bool(tool_calls)

        correction: Optional[str] = None
        if intent_text and has_tools:
            correction = self.le.enforce_intent(intent_text, tool_calls)

        tool_names = [
            tc.get("function", {}).get("name", "")
            if isinstance(tc, dict) else str(tc)
            for tc in tool_calls
        ]
        action_type = self.le.detect_action_type(tool_names) if has_tools else "general"
        act_guidance = self.le.get_guidance(action_type) if has_tools else ""

        # ── Layer 2: Routing ────────────────────────────────────────
        matched_route = _match_route(intent_text or user_message)
        if matched_route is None:
            # Default fallback — never points at a phantom skill
            skill_name = None
            fallback_action = action_type
        else:
            skill_name = matched_route["skill"]
            fallback_action = matched_route["action"]

        # ── Layer 3: Execution guidance assembly ────────────────────
        grounding = self.le.guidance_for_model()
        evidence_status = self.evidence.guidance_for_model()

        # Parallel-router: only meaningful when there are real tool calls
        classified_calls: dict[str, list[dict]] = {}
        parallel_safe = True
        if has_tools:
            classified_calls = self.le.classify_calls(tool_calls)
            parallel_safe = self.le.can_run_concurrently(tool_names)

        guidance_parts: list[str] = []
        if intent_text:
            guidance_parts.append(f"[Intent] {intent_text}")
        if correction:
            guidance_parts.append(f"[Enforce] {correction}")
        if act_guidance:
            guidance_parts.append(f"[ACT:{action_type}] {act_guidance}")
        if skill_name:
            guidance_parts.append(f"[Route] skill={skill_name} action={fallback_action}")
        if grounding:
            guidance_parts.append(f"[Grounding] {grounding}")
        if evidence_status:
            guidance_parts.append(f"[Evidence] {evidence_status}")
        if not parallel_safe and has_tools:
            guidance_parts.append("[Parallel] NOT safe — run sequentially")
        elif parallel_safe and has_tools:
            guidance_parts.append("[Parallel] safe — can run concurrently")

        return {
            "success": True,
            "intent": intent_text,
            "layers": {
                "intent": {
                    "text": intent_text,
                    "enforced": bool(correction),
                    "correction": correction,
                },
                "routing": {
                    "matched_route": matched_route,
                    "skill": skill_name,
                    "action": fallback_action,
"keywords": (
                        list(matched_route.get("keywords")) if matched_route else []
                    ),
                },
                "execution": {
                    "act_guidance": act_guidance,
                    "grounding": grounding,
                    "evidence_status": evidence_status,
                    "parallel_safe": parallel_safe,
                    "can_parallel": parallel_safe,
                    "classified_calls": classified_calls,
                },
            },
            "error": None,
        }

    def new_turn(self) -> None:
        """Reset loop state for a new conversation turn."""
        self.le.new_turn()
        self.evidence.new_turn()


def _match_route(text: str) -> Optional[dict[str, Any]]:
    """Return the first routing entry whose keywords appear in text."""
    lower = text.lower()
    for route in _ROUTES:
        for kw in route["keywords"]:
            if kw.lower() in lower:
                return route
    return None


def execute_three_layer_loop(
    user_message: str,
    tool_calls: Optional[list[dict]] = None,
    api_call_count: int = 0,
) -> dict[str, Any]:
    """Convenience: single-shot three-layer loop with no state persistence.

    Each call creates a fresh instance — stateful callers should hold
    a `ThreeLayerLoop` and call `.new_turn()` + `.execute()` instead.
    """
    loop = ThreeLayerLoop()
    return loop.execute(user_message, tool_calls, api_call_count)

def get_three_layer_loop() -> ThreeLayerLoop:
    """Factory: returns a fresh ThreeLayerLoop instance.

    This function is imported by ``agent/__init__.py`` to expose a
    simple constructor for callers that want the stateful form.
    """
    return ThreeLayerLoop()
