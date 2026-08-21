"""Loop Engineering v2 — unified adapter layer.

Provides a single entry point for all v2 modules, making it easy to
integrate into any agent framework (Hermes, Codex, custom).

Usage:
    from agent.loop_engineering import LoopEngineering

    le = LoopEngineering()
    intent = le.extract_intent(user_message)
    correction = le.enforce_intent(intent, tool_calls)
    audit = le.audit_turn(messages, final_response)
    classified = le.classify_calls(tool_calls)

Or import individual functions:
    from agent.loop_engineering import extract_intent, enforce_intent, EvidenceTracker
"""


from typing import Any, Optional

# Re-export all public APIs from the individual modules
from .intent_layer import (
    extract_intent,
    inject_into_system_prompt,
    should_activate,
    enforce_intent,
    classify_intent,
)
from .action_pattern import (
    detect_action_type,
    get_guidance,
    build_act_prefix,
    should_inject,
)
from .evidence_tracker import (
    EvidenceEntry,
    EvidenceTracker,
    classify_tool_result,
    update_tracker_from_tool_call,
    extract_claims,
    find_failed_mutations,
    audit_turn,
    has_unverified_tool_results,
    generate_audit_report,
    MUTATING_TOOLS,
)
from .parallel_router import (
    classify_calls,
    can_run_concurrently,
    CONCURRENT_SAFE_TOOLS,
    DEPENDENT_OPERATIONS,
)


class LoopEngineering:
    """Unified facade for Loop Engineering v2 modules.

    Compatible with any agent framework: Hermes, Codex, or custom.
    Stateless — safe to instantiate once and reuse across turns.
    """

    def __init__(self):
        self.tracker = EvidenceTracker()

    # ---- Intent Layer ----

    def extract_intent(self, user_message: str) -> Optional[str]:
        """Extract one-line intent from user message."""
        return extract_intent(user_message)

    def inject_intent(self, system_prompt: str, intent: str) -> str:
        """Append intent block to system prompt."""
        return inject_into_system_prompt(system_prompt, intent)

    def should_activate_intent(self, api_call_count: int, has_tool_calls: bool = False) -> bool:
        """Check if intent layer should activate this turn."""
        return should_activate(api_call_count, has_tool_calls)

    def enforce_intent(self, intent: str, tool_calls: list[dict]) -> Optional[str]:
        """Check if tool calls deviate from intent. Returns correction or None."""
        return enforce_intent(intent, tool_calls)

    def classify_intent(self, text: str) -> dict:
        """Classify user intent with risk tier, confidence, and tags."""
        return classify_intent(text)

    # ---- Action Pattern ----

    def detect_action_type(self, tool_names: list[str]) -> str:
        """Classify action type: edit_write, run_command, search_find, general."""
        return detect_action_type(tool_names)

    def get_guidance(self, action_type: str) -> str:
        """Get ACT framework guidance for action type."""
        return get_guidance(action_type)

    def build_act_prefix(self, tool_names: list[str]) -> str:
        """Build ACT prefix text for system prompt injection."""
        return build_act_prefix(tool_names)

    def should_inject_act(self, api_call_count: int, has_tool_calls: bool) -> bool:
        """Check if ACT guidance should be injected."""
        return should_inject(api_call_count, has_tool_calls)

    # ---- Grounding Ledger & Progress Audit ----

    def new_turn(self) -> None:
        """Reset tracker state for a new turn."""
        self.tracker.new_turn()

    def record_read(self, tool_name: str, path: str, content: str) -> None:
        """Record a read operation as VERIFIED."""
        self.tracker.record_read(tool_name, path, content)

    def record_write(self, tool_name: str, path: str, success: bool = True) -> None:
        """Record a write operation, invalidating stale reads."""
        self.tracker.record_write(tool_name, path, success)

    def guidance_for_model(self) -> Optional[str]:
        """Get grounding guidance text for the model."""
        return self.tracker.guidance_for_model()

    def audit_turn(self, messages: list[dict], final_response: str) -> dict:
        """Full structured audit of a completed turn."""
        return self.tracker.audit_structured(messages, final_response)

    def termination_check(self) -> tuple[bool, list[str]]:
        """Check if the turn should terminate."""
        return self.tracker.termination_check()

    # ---- Parallel Router ----

    def classify_calls(self, tool_calls: list[dict]) -> dict[str, list[dict]]:
        """Classify tool calls as concurrent or sequential."""
        return classify_calls(tool_calls)

    def can_run_concurrently(self, tool_names: list[str]) -> bool:
        """Quick check if tools can run in parallel."""
        return can_run_concurrently(tool_names)

    # ---- Utility ----

    def get_tracker(self) -> EvidenceTracker:
        """Get the underlying EvidenceTracker for advanced use."""
        return self.tracker


__all__ = [
    # Facade class
    "LoopEngineering",
    # Intent Layer
    "extract_intent",
    "inject_into_system_prompt",
    "should_activate",
    "enforce_intent",
    "classify_intent",
    # Action Pattern
    "detect_action_type",
    "get_guidance",
    "build_act_prefix",
    "should_inject",
    # Evidence Tracker
    "EvidenceEntry",
    "EvidenceTracker",
    "classify_tool_result",
    "update_tracker_from_tool_call",
    "extract_claims",
    "find_failed_mutations",
    "audit_turn",
    "has_unverified_tool_results",
    "generate_audit_report",
    "MUTATING_TOOLS",
    # Parallel Router
    "classify_calls",
    "can_run_concurrently",
    "CONCURRENT_SAFE_TOOLS",
    "DEPENDENT_OPERATIONS",
]
