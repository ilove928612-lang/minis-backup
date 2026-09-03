# Three-Layer Loop Integration Architecture

**Discovered:** 2026-08-10 during debugging of "三层Loop输出决策 + five-agent闭环" bug.
**Updated:** 2026-08-10 with confirmed bug analysis from source code audit.

## File Location

```
agent/three_layer_loop.py  (103 lines)
```

Also exported via `agent/__init__.py` as `ThreeLayerLoop`, `get_three_layer_loop`, `execute_three_layer_loop`.

## Integration Point

`run_agent.py` lines **11030–11031**, inside the main conversation while-loop (after `while (api_call_count < self.max_iterations and self.iteration_budget.remaining > 0) or self._budget_grace_call`):

```python
from agent.three_layer_loop import execute_three_layer_loop
_loop_result = execute_three_layer_loop(original_user_message if i == 0 else "", [])
```

**Critical constraint:** The user message is passed only on iteration 0 (`i == 0`). On all subsequent iterations, an empty string `""` is passed. This means the three-layer loop only receives meaningful input on the very first loop iteration — if the bug manifests on iteration N>0, the loop is operating on empty input.

**Tool calls passed as:** `[]` (empty list), always. The `tool_calls` parameter exists but is never populated.

## Confirmed Bugs (2026-08-10 Source Audit)

Three confirmed defects in `three_layer_loop.py`:

### Bug #1: `self.le` and `self.evidence` Created But Never Used

```python
def __init__(self):
    self.le = LoopEngineering()       # ← created, never used in execute()
    self.evidence = EvidenceTracker()  # ← created, never used in execute()

def execute(self, user_message: str, tool_calls: list | None = None) -> dict:
    # tool_calls → never used
    # self.le   → never called
    # self.evidence → never called
    # Only extract_intent() from intent_layer is called
```

`LoopEngineering` (from `agent/loop_engineering.py`) has 136/136 passing tests and exposes valuable methods that `execute()` **completely bypasses**:

| Bypassed Method | Purpose |
|-----------------|---------|
| `le.enforce_intent(intent, tool_calls)` | Intent constraint against actual tool calls |
| `le.audit_turn(messages, final_response)` | Post-turn progress audit |
| `le.classify_calls(tool_calls)` | Parallel/sequential tool classification |
| `le.tracker.*` methods | Evidence chain verification |

`EvidenceTracker` (from `agent/evidence_tracker.py`, 545 lines) tracks tool call evidence (VERIFIED/STALE/UNVERIFIED), detects completion claims, and finds failed mutations. **None of this runs because `execute()` never touches `self.evidence`.**

**Impact:** The three-layer loop claims to integrate Intent + Grounding/Evidence + Audit, but actually only performs intent extraction. Layer 2 and 3 are hardcoded stubs.

### Bug #2: `tool_calls` Parameter Is a Dead Input

`execute(user_message, tool_calls)` receives `tool_calls` but:
- Never passes it to `le.enforce_intent()` (which needs it)
- Never passes it to `le.classify_calls()` (which needs it)
- Never passes it to `evidence_tracker.update_tracker_from_tool_call()` (which needs it)

Even though `run_agent.py` always passes `[]`, the `tool_calls` argument should at minimum be forwarded to the modules that need it. If `run_agent.py` is fixed to pass real tool calls, the current code would still ignore them.

### Bug #3: "five-agent" Skill Reference Is Dead Code

```python
result["layers"]["skills"] = {
    "success": True,
    "mode": "auto",
    "skill": "five-agent"   # ← does NOT exist in skill library
}
```

Confirmed via `skills_list` — no skill named "five-agent" exists. The routing map only has 5 hard-coded entries; everything else falls through to this dead reference.

### Bug #4: `intent_layer.py` Question-Word Stripping Causes Silent Degradation

`intent_layer.py` `_PREFIX_VERBS` regex (lines 27-45) treats Chinese question words (`怎么/如何/为什么/什么/哪里/什么时候/谁/是不是/有没有/能不能/好不好/怎样`) as "prefix verbs to strip". 

After stripping, if no action verb matches the remainder, `extract_intent()` returns `None`, and `ThreeLayerLoop.execute()` silently falls back to `{"type": "general", "text": str(user_message)}`. This means diagnostic questions like "为什么这个会挂" lose the question word, have no remaining action verb, and produce a generic fallback intent.

## Loop Result Handling

`_loop_result` is a dict captured from the function return. Whether it is subsequently consumed/acted upon by downstream code is the key question for the bug investigation. **Verify downstream usage** by checking `grep -n "_loop_result\|loop_result" run_agent.py` — if the result dict is captured but never read, the three-layer loop is a no-op.

## Routing Logic

The module imports:
- `LoopEngineering` from `agent.loop_engineering` — **NEVER USED in execute()**
- `extract_intent` from `agent.intent_layer` — **the ONLY thing actually called**
- `EvidenceTracker` from `agent.evidence_tracker` — **NEVER USED in execute()**

## Five-Agent Fallback Reference

`agent/three_layer_loop.py` references a `"five-agent"` skill (as a fallback/route target). This skill does **not** exist in the Hermes skill library (`skills_list` confirmed). This is dead code — either the skill is missing, the routing path is dead code, or the skill name is misconfigured.

## Debug Checklist

```bash
# 1. Verify downstream consumption of _loop_result
grep -n "_loop_result\|loop_result" run_agent.py

# 2. Check all three_layer_loop import sites
grep -rn "three_layer_loop" /h/hermes-agent/nous-hermes-agent/ --include="*.py"

# 3. Check if "five-agent" skill exists anywhere
find /h/hermes-agent/nous-hermes-agent/ -name "*five*agent*" -o -name "*five-agent*" 2>/dev/null

# 4. Test execute_three_layer_loop in isolation
python -c "
from agent.three_layer_loop import execute_three_layer_loop
result = execute_three_layer_loop('test message', [])
print(result)
"
```

## Related Modules

| Module | Role | Actually Used? |
|--------|------|----------------|
| `agent/three_layer_loop.py` | Entry point — orchestrates 3-layer flow | Partial (only Layer 1) |
| `agent/loop_engineering.py` | Loop engineering core (imported) | **NO — imported but never called** |
| `agent/intent_layer.py` | Intent extraction (imported) | Yes |
| `agent/evidence_tracker.py` | Evidence tracking (imported) | **NO — imported but never called** |
| `agent/conversation_loop.py` | Main loop host (~5000+ lines) | Host integration |