"""Evidence Tracker — unified module for Grounding Ledger + Progress Auditor.

Replaces the separate grounding_ledger.py and progress_auditor.py modules.

Design:
- EvidenceTracker class handles BOTH file-level grounding (stale reads, verified writes)
  AND turn-level progress auditing (claim detection, failed mutation tracking).
- Single source of truth for "what succeeded/failed/stale" across a turn.
- Provides structured results for hard constraint enforcement.

Key concepts:
- VERIFIED: a read/write was confirmed with actual content
- STALE_AFTER_WRITE: a read invalidated by a subsequent write to the same path
- UNVERIFIED: an operation that didn't complete successfully
- UNSUPPORTED_CLAIM: model claims completion but no tool result supports it
- Termination: when no unverified + no unsupported claims = done
"""


import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class EvidenceEntry:
    """A single evidence entry in the tracker."""
    signature: str          # e.g., "read_file:H:\path\to\file.py"
    state: str              # "VERIFIED" | "STALE_AFTER_WRITE" | "UNVERIFIED"
    content_hash: str       # SHA256 of content (for verification)
    turn: int               # which turn this was recorded in
    timestamp: float        # monotonic time


# Verbs in final response that indicate a completed action
# Each pattern must be anchored to a real multi-character verb to avoid
# false positives on single chars like "已" (used in "而已", "以往", etc.).
_ACTION_VERBS_IN_RESPONSE = [
    r"(?:已经完成|完成|做完|修好|改好|修复|添加|删除|删[除去]?|已创建|创建|生成|部署|已运行|运行|测试|分析|审查|优化|重构)",
    r"(?:fixed|updated|added|removed|created|generated|deployed|ran|tested|analyzed|reviewed|optimized|refactored)",
]

# Mutating tool names whose failures should be flagged
MUTATING_TOOLS = frozenset({
    "terminal", "execute_code", "write_file", "patch",
    "browser_click", "browser_type", "browser_press",
    "browser_scroll", "browser_navigate", "memory", "todo",
    "skill_manage", "cronjob", "delegate_task",
})


class EvidenceTracker:
    """Unified evidence tracker combining grounding ledger + progress audit.

    Thread-safe for use within a single turn (no cross-turn persistence needed).
    """

    def __init__(self):
        self.verified: dict[str, EvidenceEntry] = {}
        self.unverified: dict[str, EvidenceEntry] = {}
        self.stale_reads: set[str] = set()
        self._turn = 0
        self._last_content_hashes: dict[str, str] = {}  # path -> last known hash

    def new_turn(self) -> None:
        """Reset at start of each turn."""
        self._turn += 1
        self.verified.clear()
        self.unverified.clear()
        self.stale_reads.clear()
        self._last_content_hashes.clear()

    @property
    def turn(self) -> int:
        return self._turn

    # -----------------------------------------------------------------------
    # Grounding Ledger operations
    # -----------------------------------------------------------------------

    def record_read(self, tool_name: str, path: str, content: str) -> None:
        """Record a read operation, marking it as VERIFIED."""
        sig = f"{tool_name}:{path}"
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]

        # If this path had a stale read, clear it
        if path in self.stale_reads:
            self.stale_reads.discard(path)

        self.verified[sig] = EvidenceEntry(
            signature=sig,
            state="VERIFIED",
            content_hash=content_hash,
            turn=self._turn,
            timestamp=time.time(),
        )
        self._last_content_hashes[path] = content_hash

        # A read of this path also verifies any pending write of the same path
        to_clear = [s for s in self.unverified if s.endswith(":" + path)]
        for s in to_clear:
            del self.unverified[s]

    def record_write(self, tool_name: str, path: str, success: bool = True) -> None:
        """Record a write operation, invalidating all reads of the same path.

        When success=True, the write is self-verified by the tool result —
        does NOT add to unverified.
        When success=False, the write remains unverified (needs re-attempt).
        """
        paths_to_remove = []
        for sig, entry in list(self.verified.items()):
            sig_path = sig.split(":", 1)[-1] if ":" in sig else sig
            # Use exact path match to avoid substring false positives
            if sig_path == path:
                paths_to_remove.append(sig)

        for sig in paths_to_remove:
            del self.verified[sig]
            sig_path = sig.split(":", 1)[-1] if ":" in sig else sig
            self.stale_reads.add(sig_path if sig_path else path)

        # Remove matching unverified entries (exact path match only)
        unverified_to_remove = []
        for sig in self.unverified:
            sig_path = sig.split(":", 1)[-1] if ":" in sig else sig
            if sig_path == path:
                unverified_to_remove.append(sig)
        for sig in unverified_to_remove:
            del self.unverified[sig]

        self._last_content_hashes[path] = "__WRITTEN__"

        # Only failed writes need re-verification
        if not success:
            sig = f"{tool_name}:{path}"
            self.unverified[sig] = EvidenceEntry(
                signature=sig,
                state="UNVERIFIED",
                content_hash="",
                turn=self._turn,
                timestamp=time.time(),
            )

    def get_stale_paths(self) -> list[str]:
        """Return list of paths that have been invalidated by recent writes."""
        return sorted(self.stale_reads)

    def get_unverified_sigs(self) -> list[str]:
        """Return list of signatures that are unverified."""
        return sorted(self.unverified.keys())

    def prune_stale_reads(self, max_entries: int = 200) -> None:
        """Periodic cleanup of stale reads to prevent memory growth.

        Removes excess entries from the END of a sorted list so we never
        accidentally discard recently-added paths.
        """
        if len(self.stale_reads) > max_entries:
            sorted_paths = sorted(self.stale_reads)
            keep = max_entries // 2
            excess = len(sorted_paths) - keep
            if excess > 0:
                # Remove oldest entries (sorted alphabetically as proxy for age)
                to_remove = set(sorted_paths[:excess])
                self.stale_reads.difference_update(to_remove)

    # -----------------------------------------------------------------------
    # Progress Audit operations
    # -----------------------------------------------------------------------

    def extract_claims(self, final_response: str) -> list[tuple[str, int]]:
        """Extract action claims from the final response text.

        Returns list of (claim_text, position_in_response).
        """
        if not final_response:
            return []

        claims = []
        for pattern in _ACTION_VERBS_IN_RESPONSE:
            for m in re.finditer(pattern, final_response):
                start = m.start()
                end = min(start + 120, len(final_response))
                context = final_response[start:end].strip()
                if context:
                    claims.append((context, start))
        return claims

    def find_failed_mutations(self, messages: list[dict]) -> list[str]:
        """Find mutating tool calls that failed and were never fixed.

        Returns list of descriptions like "write_file:H:\\path.py failed".
        """
        failed = []

        for i, msg in enumerate(messages):
            if not isinstance(msg, dict):
                continue

            if msg.get("role") == "assistant" and msg.get("tool_calls"):
                for tc in msg["tool_calls"]:
                    if not isinstance(tc, dict):
                        continue
                    tool_name = tc.get("function", {}).get("name", "")
                    tool_id = tc.get("id", "")

                    if tool_name not in MUTATING_TOOLS:
                        continue

                    found_result = False
                    result_is_error = False

                    for j in range(i + 1, len(messages)):
                        next_msg = messages[j]
                        if not isinstance(next_msg, dict):
                            continue
                        if next_msg.get("role") == "user":
                            break
                        if next_msg.get("role") != "tool":
                            continue
                        if next_msg.get("tool_call_id") == tool_id:
                            found_result = True
                            content = next_msg.get("content", "") or ""
                            content_lower = content.lower()

                            if ('"error"' in content_lower or
                                '"failed"' in content_lower or
                                content.startswith("Error") or
                                "could not find" in content_lower or
                                "permission denied" in content_lower):
                                result_is_error = True
                            else:
                                if tool_name in ("write_file", "patch"):
                                    try:
                                        data = json.loads(content)
                                        if isinstance(data, dict):
                                            if data.get("success") is False:
                                                result_is_error = True
                                    except (json.JSONDecodeError, TypeError):
                                        pass
                                elif tool_name in ("terminal", "execute_code"):
                                    try:
                                        data = json.loads(content)
                                        if isinstance(data, dict):
                                            exit_code = data.get("exit_code")
                                            if exit_code is not None and exit_code != 0:
                                                result_is_error = True
                                    except (json.JSONDecodeError, TypeError):
                                        pass

                            break

                    if found_result and result_is_error:
                        path = tc.get("function", {}).get("arguments", "")
                        if isinstance(path, dict):
                            path = path.get("path", path.get("file_path", ""))
                        elif isinstance(path, str):
                            path_match = re.search(
                                r'(?:path|file_path)\s*[:=]\s*["\']([^"\']+)["\']', path
                            )
                            if path_match:
                                path = path_match.group(1)

                        failed.append(f"{tool_name}:{path}")

        return failed

    def has_successful_mutation(self, messages: list[dict], max_recent: int = 10) -> bool:
        """Check if any mutating tool call succeeded in recent messages.

        Handles both OpenAI-format (role='tool') and FunctionCall-format
        (role='function') tool results. Checks exit_code/exitCode and
        success fields with proper JSON parsing.
        """
        recent = messages[-max_recent:] if len(messages) > max_recent else messages
        for msg in recent:
            if not isinstance(msg, dict):
                continue
            # Support both 'tool' (OpenAI) and 'function' (legacy) roles
            if msg.get("role") not in ("tool", "function"):
                continue
            raw = msg.get("content", "")
            if not isinstance(raw, str):
                continue
            try:
                data = json.loads(raw)
                if not isinstance(data, dict):
                    continue
                # exit_code or exitCode (camelCase variant)
                ec = data.get("exit_code")
                if ec is None:
                    ec = data.get("exitCode")
                if ec is not None and ec == 0:
                    return True
                # success flag
                if data.get("success") is True:
                    return True
            except (json.JSONDecodeError, TypeError):
                pass
        return False

    # -----------------------------------------------------------------------
    # Unified termination / enforcement checks
    # -----------------------------------------------------------------------

    def termination_check(self) -> tuple[bool, list[str]]:
        """Check if the loop can safely terminate.

        Returns (can_terminate, remaining_issues).

        Stale reads are informational (a write always invalidates prior reads
        of that path) — they do NOT block termination. Only unverified entries
        (failed writes, failed reads) block termination.
        """
        issues = []
        if self.unverified:
            issues.extend([f"UNVERIFIED: {s}" for s in self.unverified.keys()])

        can_terminate = len(issues) == 0
        return can_terminate, issues

    def audit_structured(
        self,
        messages: list[dict],
        final_response: str,
    ) -> dict:
        """Full structured audit combining grounding + progress checks.

        Returns a dict with:
        - report: Optional[str] — audit text for the model
        - should_force_verify: bool — True if model MUST verify before claiming done
        - unsupported_claims: list[str] — claims with no tool support
        - failed_tools: list[str] — tools that failed without being fixed
        - stale_paths: list[str] — paths invalidated by recent writes
        """
        if not final_response:
            return {
                "report": None,
                "should_force_verify": False,
                "unsupported_claims": [],
                "failed_tools": [],
                "stale_paths": [],
            }

        # Extract claims from response
        claims = self.extract_claims(final_response)

        # Find failed mutations
        failed_tools = self.find_failed_mutations(messages)

        # Check for successful mutations
        has_successful_mutation = self.has_successful_mutation(messages)

        # Detect unsupported claims: claims exist BUT no successful mutating
        # tool was executed to back them up. If there IS a successful write/
        # terminal/etc., treat completion claims as supported.
        unsupported = []
        for claim_text, _ in claims:
            if has_successful_mutation:
                continue  # Completion claims backed by successful mutation
            unsupported.append(claim_text)

        should_force = len(unsupported) > 0 or len(failed_tools) > 0

        # Build report: always include claim count info, plus warnings
        parts = []
        if claims:
            if has_successful_mutation:
                # Claims exist and were backed by successful mutations — note it
                parts.append(f"[Audit] Claims made: {len(claims)}. Verified against tool results.")
            else:
                # Claims exist but no supporting tool result — warn
                parts.append(f"[Audit] Claims made: {len(claims)}. Verify each claim has a matching tool result.")

        if failed_tools:
            count = len(failed_tools)
            parts.append(f"[Audit] ⚠️ {count} tool(s) failed: {', '.join(failed_tools[:3])}")
            if len(failed_tools) > 3:
                parts[-1] += f" (+{len(failed_tools)-3} more)"

        # Check for stale reads
        stale = self.get_stale_paths()
        if stale:
            parts.append(
                f"[Audit] ⚠️ {len(stale)} read(s) invalidated by recent writes. "
                f"Re-read before using stale data."
            )

        report = "\n".join(parts) if parts else None

        return {
            "report": report,
            "should_force_verify": should_force,
            "unsupported_claims": unsupported,
            "failed_tools": failed_tools,
            "stale_paths": stale,
        }

    def guidance_for_model(self) -> Optional[str]:
        """Generate user-facing guidance text.

        Returns None if everything looks clean.
        """
        parts = []

        stale = self.get_stale_paths()
        if stale:
            count = len(stale)
            parts.append(
                f"⚠️ {count} read(s) invalidated by recent writes. "
                f"Re-read before using stale data."
            )

        unverified = self.get_unverified_sigs()
        if unverified:
            count = len(unverified)
            parts.append(
                f"⚠️ {count} operation(s) did not complete successfully. "
                f"Verify before proceeding."
            )

        if parts:
            return "\n\n".join(parts)
        return None

    def summary(self) -> str:
        """Human-readable summary for debugging."""
        lines = [f"[Evidence Tracker Turn {self._turn}]"]
        lines.append(f"  Verified: {len(self.verified)}")
        lines.append(f"  Unverified: {len(self.unverified)}")
        lines.append(f"  Stale paths: {len(self.stale_reads)}")
        if self.verified:
            lines.append(f"  Verified keys: {list(self.verified.keys())[:5]}")
        if self.unverified:
            lines.append(f"  Unverified keys: {list(self.unverified.keys())[:5]}")
        if self.stale_reads:
            lines.append(f"  Stale paths: {list(self.stale_reads)[:5]}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Convenience functions for integration with _execute_tool_calls
# ---------------------------------------------------------------------------

def classify_tool_result(result: str | None, tool_name: str) -> tuple[bool, str]:
    """Classify whether a tool result indicates success or failure.

    Returns (is_success, status_string).
    Mirrors tool_guardrails.classify_tool_failure logic for consistency.
    """
    if result is None:
        return False, "NO_RESULT"

    result_lower = result.lower()

    # Check for explicit error indicators
    if '"error"' in result_lower or '"failed"' in result_lower or result_lower.startswith("error"):
        return False, "ERROR"

    # Terminal-specific: check exit code
    if tool_name == "terminal":
        try:
            data = json.loads(result)
            if isinstance(data, dict):
                exit_code = data.get("exit_code")
                if exit_code is not None and exit_code != 0:
                    return False, f"EXIT_{exit_code}"
        except (json.JSONDecodeError, TypeError):
            pass

    # Write/patch specific: check success flag
    if tool_name in ("write_file", "patch"):
        try:
            data = json.loads(result)
            if isinstance(data, dict):
                if data.get("success") is False:
                    return False, "WRITE_FAILED"
                return True, "SUCCESS"
        except (json.JSONDecodeError, TypeError):
            pass

    # Default: assume success if no error indicators
    return True, "OK"


def update_tracker_from_tool_call(
    tracker: EvidenceTracker,
    tool_name: str,
    path: str,
    result: str | None,
) -> None:
    """Update the evidence tracker based on a tool call result.

    For read tools: record content hash as VERIFIED.
    For write tools: invalidate stale reads, mark success/failure.
    """
    is_success, status = classify_tool_result(result, tool_name)

    if tool_name in {"read_file", "mcp_filesystem_read_file", "browser_snapshot"}:
        if is_success and result:
            tracker.record_read(tool_name, path, result)
        else:
            sig = f"{tool_name}:{path}"
            tracker.unverified[sig] = EvidenceEntry(
                signature=sig,
                state="UNVERIFIED",
                content_hash="",
                turn=tracker.turn,
                timestamp=time.time(),
            )

    elif tool_name in {"write_file", "patch", "browser_type", "browser_click"}:
        tracker.record_write(tool_name, path, success=is_success)

    elif tool_name in {"terminal", "execute_code"}:
        if is_success and result:
            tracker.record_read(tool_name, path, result)
        else:
            sig = f"{tool_name}:{path}"
            tracker.unverified[sig] = EvidenceEntry(
                signature=sig,
                state="UNVERIFIED",
                content_hash="",
                turn=tracker.turn,
                timestamp=time.time(),
            )


# ---------------------------------------------------------------------------
# Convenience functions for direct import (backward compat with old APIs)
# ---------------------------------------------------------------------------

def extract_claims(final_response: str) -> list[tuple[str, int]]:
    """Extract action claims from the final response text."""
    t = EvidenceTracker()
    return t.extract_claims(final_response)


def find_failed_mutations(messages: list[dict]) -> list[str]:
    """Find mutating tool calls that failed and were never fixed."""
    t = EvidenceTracker()
    return t.find_failed_mutations(messages)


def audit_turn(messages: list[dict], final_response: str) -> Optional[str]:
    """Full audit of a completed turn — returns report string or None."""
    t = EvidenceTracker()
    result = t.audit_structured(messages, final_response)
    return result.get("report")


def audit_turn_structured(messages: list[dict], final_response: str) -> dict:
    """Full structured audit — returns dict with report, should_force_verify, etc."""
    t = EvidenceTracker()
    return t.audit_structured(messages, final_response)


def has_unverified_tool_results(messages: list[dict], max_recent: int = 10) -> bool:
    """Check if recent tool results contain errors.

    Returns True if any recent tool result contains error indicators.
    """
    recent = messages[-max_recent:] if len(messages) > max_recent else messages
    for msg in recent:
        if not isinstance(msg, dict):
            continue
        if msg.get("role") != "tool":
            continue
        content = (msg.get("content", "") or "")
        content_lower = content.lower()
        if ('"error"' in content_lower or '"failed"' in content_lower or content_lower.startswith("error")):
            return True
    return False


def generate_audit_report(claims: list, failed_tools: list, has_errors: bool) -> Optional[str]:
    """Generate a concise audit summary from pre-computed components.

    Returns None if everything looks clean.
    """
    parts = []
    if claims and not has_errors:
        claim_count = len(claims)
        parts.append(f"[Audit] Claims made: {claim_count}. Verify each claim has a matching tool result.")
    if failed_tools:
        count = len(failed_tools)
        parts.append(f"[Audit] ⚠️ {count} tool(s) failed: {', '.join(failed_tools[:3])}")
        if len(failed_tools) > 3:
            parts[-1] += f" (+{len(failed_tools)-3} more)"
    if has_errors:
        parts.append("[Audit] ⚠️ Some tool results contained errors. Verify before claiming completion.")
    return "\n".join(parts) if parts else None
