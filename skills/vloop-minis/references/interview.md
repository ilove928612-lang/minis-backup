# Interview — 需求打磨(vague idea → hard PRD)

Runs INSIDE setup when Round 1 Q1 = B (user has an idea but no PRD file). Bounded frontier interview, then one-pass synthesis. Technique adapted from mattpocock/skills (`grilling`, `batch-grill-me`, `to-spec`, MIT).

## Rules (structural)

- **Facts are yours, decisions are the user's.** Anything discoverable from the environment — repo layout, current behavior, installed tools, existing schema — you look up yourself, never ask. Only genuine product decisions go to the user.
- **Frontier rounds, not one-question-at-a-time chat.** Model the feature as a decision tree. Each round asks THE ENTIRE FRONTIER: every decision whose prerequisites are already settled. A question that depends on another question still open in this round belongs to a later round. In interactive hosts use AskUserQuestion (≤4 questions per call, one call per round; split once if the frontier overflows).
- **Every question carries a recommended answer, listed first.** The user must be able to close a whole round with "按推荐" in one breath.
- **Bounded: 4 rounds max.** Frontier still non-empty at the cap → synthesize what is settled and mark the rest OPEN (see below). Never spiral into free-text interviewing — that is the anti-pattern this configurator exists to prevent.
- **Elicitation and synthesis never mix.** When the frontier empties (or the cap hits), STOP asking. Synthesis happens in one pass with zero new questions.

## Round shape

1. Open the round with ONE framing sentence (not a question): the problem as you currently understand it. The user correcting this sentence is cheaper than three wasted questions.
2. Ask the frontier: numbered, options + recommendation each. Typical round-1 decisions: who is the actor, what user-visible outcome, what is explicitly OUT. Later rounds: edge behavior, data/schema, integration points, failure handling.
3. While the user answers, run environment lookups feeding the NEXT frontier — a running lookup is an unsettled prerequisite, so only its downstream questions wait; never block the current round on it.

## Synthesis (to-spec style — no interview)

Write `.vloop/prd.json` directly:

- **stories**: cover every settled branch; each criterion falsifiable + `verify_hint` (PRD-theater check from configurator.md §Outputs applies).
- **`out_of_scope[]`**: everything explicitly excluded during the interview. The planner must never create tasks for these; the judge treats work on them as a defect, not a bonus.
- Decisions that hit the round cap unresolved → story-level `"notes": "OPEN: <question>"`; they surface at the first L3 gate for the human to settle, they do NOT block setup.

## Shared-understanding gate (front-door L3)

Show one compact block: story list + criteria + out_of_scope. The user confirms BEFORE ratchets are written and before Round 2 (护栏) runs — same axiom as the plan-approval gate, applied at the door. On "不对": fix only the named item and re-confirm; never reopen the whole interview.
