"""Loop Engineering for Minis — Intent → Action → Evidence → Routing."""

from .intent_layer import (
    extract_intent,
    inject_into_system_prompt,
    should_activate,
    enforce_intent,
)
from .action_pattern import (
    detect_action_type,
    get_guidance,
    build_act_prefix,
    should_inject,
)
from .parallel_router import (
    classify_calls,
    can_run_concurrently,
    CONCURRENT_SAFE_TOOLS,
    DEPENDENT_OPERATIONS,
)
from .evidence_tracker import (
    EvidenceTracker,
    EvidenceEntry,
    classify_tool_result,
    update_tracker_from_tool_call,
    extract_claims,
    find_failed_mutations,
    audit_turn,
    audit_turn_structured,
    has_unverified_tool_results,
    generate_audit_report,
)
from .three_layer_loop import (
    ThreeLayerLoop,
    execute_three_layer_loop,
    get_three_layer_loop,
)
from .loop_engineering import (
    LoopEngineering,
    MUTATING_TOOLS,
)
from .integration import (
    # Pattern 1: Ponytail
    PONYTAIL_LADDER,
    PONYTAIL_NON_LAZY,
    PONYTAIL_MODES,
    PONYTAIL_DEFAULT_MODE,
    PonytailDecision,
    climb_ponytail_ladder,
    # Pattern 2: Self-Evolve
    PostEditCheck,
    PostEditVerifier,
    POST_EDIT_VERIFY_COMMANDS,
    # Pattern 3: Auto-SOP
    AUTO_SOP_THRESHOLD,
    ErrorPattern,
    AutoSOPEngine,
    # Pattern 4: Critic
    CriticVerdict,
    CriticGate,
    # Pattern 5: Verifier
    VerificationResult,
    TwoStageVerifier,
    # Unified Integration
    IntegrationState,
    build_integration_prompt,
    integration_post_verify_hook,
    integration_pre_round_hook,
    integration_critic_gate,
    integration_verify,
)

__all__ = [
    # Intent
    "extract_intent",
    "inject_into_system_prompt",
    "should_activate",
    "enforce_intent",
    # Action Pattern
    "detect_action_type",
    "get_guidance",
    "build_act_prefix",
    "should_inject",
    # Parallel Router
    "classify_calls",
    "can_run_concurrently",
    "CONCURRENT_SAFE_TOOLS",
    "DEPENDENT_OPERATIONS",
    # Evidence Tracker
    "EvidenceTracker",
    "EvidenceEntry",
    "classify_tool_result",
    "update_tracker_from_tool_call",
    "extract_claims",
    "find_failed_mutations",
    "audit_turn",
    "audit_turn_structured",
    "has_unverified_tool_results",
    "generate_audit_report",
    # Three Layer Loop
    "ThreeLayerLoop",
    "execute_three_layer_loop",
    "get_three_layer_loop",
    # Loop Engineering
    "LoopEngineering",
    "MUTATING_TOOLS",
    # Integration: Ponytail + Self-Improving
    "PONYTAIL_LADDER",
    "PONYTAIL_NON_LAZY",
    "PONYTAIL_MODES",
    "PONYTAIL_DEFAULT_MODE",
    "PonytailDecision",
    "climb_ponytail_ladder",
    "PostEditCheck",
    "PostEditVerifier",
    "POST_EDIT_VERIFY_COMMANDS",
    "AUTO_SOP_THRESHOLD",
    "ErrorPattern",
    "AutoSOPEngine",
    "CriticVerdict",
    "CriticGate",
    "VerificationResult",
    "TwoStageVerifier",
    "IntegrationState",
    "build_integration_prompt",
    "integration_post_verify_hook",
    "integration_pre_round_hook",
    "integration_critic_gate",
    "integration_verify",
]

__version__ = "0.3.0"
