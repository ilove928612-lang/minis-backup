# Loop Engineering v2.0
__version__ = "2.0.0"

from .intent_layer import (
    extract_intent, inject_into_system_prompt,
    should_activate, enforce_intent,
)
from .action_pattern import (
    detect_action_type, get_guidance,
    build_act_prefix, should_inject,
)
from .evidence_tracker import (
    EvidenceTracker, audit_turn, extract_claims,
    find_failed_mutations, classify_tool_result,
    has_unverified_tool_results, generate_audit_report,
    MUTATING_TOOLS,
)
from .parallel_router import (
    classify_calls, can_run_concurrently,
    CONCURRENT_SAFE_TOOLS, DEPENDENT_OPERATIONS,
)

__all__ = [
    "extract_intent", "inject_into_system_prompt", "should_activate", "enforce_intent",
    "detect_action_type", "get_guidance", "build_act_prefix", "should_inject",
    "EvidenceTracker", "audit_turn", "extract_claims", "find_failed_mutations",
    "classify_tool_result", "has_unverified_tool_results", "generate_audit_report", "MUTATING_TOOLS",
    "classify_calls", "can_run_concurrently", "CONCURRENT_SAFE_TOOLS", "DEPENDENT_OPERATIONS",
]
