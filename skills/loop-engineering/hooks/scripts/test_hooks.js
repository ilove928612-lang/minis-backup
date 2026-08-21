#!/usr/bin/env node
"use strict";

/**
 * Test suite for all 10 loop-engineering hooks.
 * Each test pipes a mock payload to the hook script via stdin,
 * captures stdout JSON, and validates the output structure.
 */

const { execSync } = require("node:child_process");
const path = require("node:path");

const SCRIPTS_DIR = __dirname;
const SKILL_ROOT = path.resolve(SCRIPTS_DIR, "..", "..");
const CACHE_DIR = path.join(require("node:os").tmpdir(), "loop-engineering-test");

const COMMON_ENV = {
  ...process.env,
  SKILL_DIR: SKILL_ROOT,
  LOOP_CACHE_DIR: CACHE_DIR,
};

// ── Helpers ─────────────────────────────────────────────────────────

function runHook(scriptName, stdinData) {
  const scriptPath = path.join(SCRIPTS_DIR, scriptName);
  const input = stdinData ? JSON.stringify(stdinData) : "{}";
  try {
    const out = execSync(`node "${scriptPath}"`, {
      input,
      env: COMMON_ENV,
      timeout: 15000,
      encoding: "utf-8",
    });
    return JSON.parse(out);
  } catch (e) {
    if (e.status === 0) return {};
    return { _error: e.message || String(e) };
  }
}

function assert(cond, msg) {
  if (!cond) {
    console.error(`  ❌ FAIL: ${msg}`);
    failures++;
  } else {
    passes++;
  }
}

let passes = 0;
let failures = 0;

function test(name, fn) {
  console.log(`\n  ▶ ${name}`);
  try {
    fn();
  } catch (e) {
    console.error(`  ❌ EXCEPTION: ${e.message}`);
    failures++;
  }
}

// ── 1. UserPromptSubmit ────────────────────────────────────────────

test("UserPromptSubmit — extracts intent", () => {
  const r = runHook("on_user_prompt.js", { prompt: "帮我修复这个 bug，不要改其他文件" });
  assert(r && r.hookSpecificOutput, "has hookSpecificOutput");
  assert(
    r.hookSpecificOutput && r.hookSpecificOutput.additionalContext,
    "has additionalContext"
  );
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("[Current Task]"), "contains [Current Task]");
  assert(ctx.includes("Intent"), "contains Intent line");
});

test("UserPromptSubmit — empty prompt returns empty", () => {
  const r = runHook("on_user_prompt.js", { prompt: "" });
  assert(Object.keys(r).length === 0 || !r.hookSpecificOutput, "empty prompt → no context");
});

test("UserPromptSubmit — greeting gets tier classification", () => {
  // Even greetings get a tier classification (general / tier 1)
  const r = runHook("on_user_prompt.js", { prompt: "你好" });
  if (r.hookSpecificOutput) {
    const ctx = r.hookSpecificOutput.additionalContext || "";
    assert(ctx.includes("Risk Tier"), "greeting gets tier classification");
    assert(ctx.includes("general") || ctx.includes("未指定") || ctx.includes("unspecified"),
      "general intent for greeting");
  }
});

test("UserPromptSubmit — tier 2 for high-risk intent", () => {
  const r = runHook("on_user_prompt.js", { prompt: "修复核心工作流的 bug，严格执行" });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("Risk Tier: 2"), `contains Tier 2 (got: ${ctx})`);
  assert(ctx.includes("高风险"), "contains high-risk description");
});

test("UserPromptSubmit — tier 0 for trivial intent", () => {
  const r = runHook("on_user_prompt.js", { prompt: "修一个 typo 拼写错误" });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("Risk Tier: 0"), `contains Tier 0 (got: ${ctx})`);
  assert(ctx.includes("低风险"), "contains low-risk description");
});

test("UserPromptSubmit — tier 1 for standard intent", () => {
  const r = runHook("on_user_prompt.js", { prompt: "帮我部署新版本" });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("Risk Tier: 1"), `contains Tier 1 (got: ${ctx})`);
  assert(ctx.includes("Confidence"), "contains confidence score");
});

test("UserPromptSubmit — confidence score format", () => {
  const r = runHook("on_user_prompt.js", { prompt: "重构并优化模块，严格审查核心" });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(/Confidence:\s*0\.\d+/.test(ctx), `has confidence score`);
});

// ── 2. PreToolUse ─────────────────────────────────────────────────

test("PreToolUse — tracks write operation", () => {
  const r = runHook("on_pre_tool.js", {
    calls: [
      { tool: "file_write", args: { path: "/tmp/test.py", content: "print(1)" } },
    ],
  });
  assert(r && r.hookSpecificOutput, "has hookSpecificOutput");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("[Evidence]"), "contains [Evidence]");
  assert(ctx.includes("写"), "contains write verb");
  assert(ctx.includes("/tmp/test.py"), "contains path");
});

test("PreToolUse — tracks read operation", () => {
  const r = runHook("on_pre_tool.js", {
    calls: [
      { tool: "file_read", args: { path: "/etc/passwd" } },
    ],
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("读"), "contains read verb");
});

test("PreToolUse — shell_execute extracts path", () => {
  const r = runHook("on_pre_tool.js", {
    calls: [
      { tool: "shell_execute", args: { command: "cat /tmp/foo.txt" } },
    ],
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("/tmp/foo.txt") || ctx.includes("/tmp/foo"), "extracts path from shell");
});

test("PreToolUse — empty calls returns empty", () => {
  const r = runHook("on_pre_tool.js", { calls: [] });
  assert(!r.hookSpecificOutput || !r.hookSpecificOutput.additionalContext, "empty → no context");
});

// ── 3. PostToolUse ─────────────────────────────────────────────────

test("PostToolUse — verifies successful write", () => {
  const r = runHook("on_post_tool.js", {
    calls: [
      { tool: "file_write", args: { path: "/tmp/test.js" } },
    ],
    results: [{ success: true, exit_code: 0 }],
  });
  assert(r && r.hookSpecificOutput, "has output");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("[Post-Tool Verification]"), "has verification header");
});

test("PostToolUse — detects failed write", () => {
  const r = runHook("on_post_tool.js", {
    calls: [
      { tool: "file_write", args: { path: "/tmp/fail.txt" } },
    ],
    results: [{ success: false }],
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("failed"), "marks as failed");
});

test("PostToolUse — detects non-zero exit code", () => {
  const r = runHook("on_post_tool.js", {
    calls: [
      { tool: "shell_execute", args: { command: "cat /tmp/x.sh" } },
    ],
    results: [{ exit_code: 1 }],
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("exit_code"), "reports exit code");
});

test("PostToolUse — detects edit command: git commit", () => {
  const r = runHook("on_post_tool.js", {
    calls: [
      { tool: "shell_execute", args: { command: "git commit -m 'fix bug'" } },
    ],
    results: [{ exit_code: 0 }],
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("[Edit Command Review]"), "has edit command review");
  assert(ctx.includes("git commit"), "identifies git commit");
});

test("PostToolUse — detects edit command: rm", () => {
  const r = runHook("on_post_tool.js", {
    calls: [
      { tool: "shell_execute", args: { command: "rm -rf /tmp/build/" } },
    ],
    results: [{ exit_code: 0 }],
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("[Edit Command Review]"), "has edit command review");
  assert(ctx.includes("rm"), "identifies rm");
});

test("PostToolUse — detects edit command: npm install", () => {
  const r = runHook("on_post_tool.js", {
    calls: [
      { tool: "shell_execute", args: { command: "npm install lodash" } },
    ],
    results: [{ exit_code: 0 }],
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("npm install"), "identifies npm install");
});

test("PostToolUse — no edit review for read command", () => {
  const r = runHook("on_post_tool.js", {
    calls: [
      { tool: "shell_execute", args: { command: "cat /tmp/readme.txt" } },
    ],
    results: [{ exit_code: 0 }],
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(!ctx.includes("[Edit Command Review]"), "no edit review for cat");
});

test("UserPromptSubmit — strips previous hook echo from prompt", () => {
  // Simulate prompt that contains previous hook output
  const r = runHook("on_user_prompt.js", {
    prompt: "继续修复\n[Current Task]\n# Intent: old task\n# Risk Tier: 2\n现在继续写测试",
  });
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  // New intent should be based on cleaned prompt, not the old echo
  assert(ctx.includes("Current Task"), "has current task header");
  assert(!ctx.includes("old task"), "old echo stripped");
});

test("UserPromptSubmit — includes continue field", () => {
  const r = runHook("on_user_prompt.js", { prompt: "修复这个 bug" });
  assert(r && r.continue === true, "has continue: true");
});

// ── 4. SessionStart ────────────────────────────────────────────────

test("SessionStart — outputs session info", () => {
  const r = runHook("on_session_start.js", {
    session: { sessionId: "abc123", timestamp: "2026-01-01T00:00:00Z", user: "test" },
  });
  assert(r && r.hookSpecificOutput, "has output");
  assert(r.continue === true, "has continue: true");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("Session Start"), "has session start header");
  assert(ctx.includes("abc123"), "includes session ID");
});

test("SessionStart — first run shows onboarding guidance", () => {
  // Use unique cache dir so onboarding triggers fresh
  const testEnv = { ...COMMON_ENV, LOOP_CACHE_DIR: "/tmp/loop-onboard-fresh" };
  try { require("child_process").execSync("rm -rf /tmp/loop-onboard-fresh", { env: process.env }); } catch {}

  const out = require("child_process").execSync(
    `node /var/minis/skills/loop-engineering/hooks/scripts/on_session_start.js`,
    { input: JSON.stringify({ session: { sessionId: "first" } }), env: testEnv, timeout: 15000, encoding: "utf-8" }
  ).trim();
  const r = JSON.parse(out);
  assert(r.continue === true, "has continue: true");
  const ctx = r.hookSpecificOutput.additionalContext;
  assert(ctx.includes("Loop Engineering"), "has onboarding message");
  assert(ctx.includes("Risk tiers"), "onboarding includes tier info");
  assert(ctx.includes("Evidence tracking"), "onboarding includes evidence info");
});

test("SessionStart — second run skips onboarding", () => {
  const out = require("child_process").execSync(
    `node /var/minis/skills/loop-engineering/hooks/scripts/on_session_start.js`,
    { input: JSON.stringify({ session: { sessionId: "second" } }), env: { ...COMMON_ENV, LOOP_CACHE_DIR: "/tmp/loop-onboard-fresh" }, timeout: 15000, encoding: "utf-8" }
  ).trim();
  const r = JSON.parse(out);
  const ctx = r.hookSpecificOutput.additionalContext;
  assert(!ctx.includes("Loop Engineering"), "onboarding not repeated");
  assert(!ctx.includes("This message will not appear again"), "no farewell text on repeat");
});

test("SessionStart — marker file persists", () => {
  const markerPath = "/tmp/loop-onboard-fresh/.onboarded";
  assert(require("fs").existsSync(markerPath), "marker file exists");
  const content = require("fs").readFileSync(markerPath, "utf-8").trim();
  assert(new Date(content).toString() !== "Invalid Date", "marker contains valid ISO timestamp");
});

// ── 5. SessionEnd ──────────────────────────────────────────────────

test("SessionEnd — flushes audit log", () => {
  const r = runHook("on_session_end.js", {});
  assert(r && r.hookSpecificOutput, "has output");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("Session End"), "has session end header");
  assert(ctx.includes("Audit log flushed"), "confirms flush");
});

// ── 6. Stop ────────────────────────────────────────────────────────

test("Stop — preserves state", () => {
  const r = runHook("on_stop.js", { reason: "user cancelled" });
  assert(r && r.hookSpecificOutput, "has output");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("[Stop]"), "has stop header");
  assert(ctx.includes("user cancelled"), "includes reason");
});

// ── 7. SubagentStart ──────────────────────────────────────────────

test("SubagentStart — passes parent intent", () => {
  const r = runHook("on_subagent_start.js", {
    subagent: { name: "coder", task: "write module A" },
  });
  assert(r && r.hookSpecificOutput, "has output");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("Sub-agent Start"), "has sub-agent start header");
  assert(ctx.includes("coder"), "includes agent name");
});

// ── 8. SubagentStop ────────────────────────────────────────────────

test("SubagentStop — records completion", () => {
  const r = runHook("on_subagent_stop.js", {
    subagent: { name: "coder" },
    result: "Module A written to /tmp/a.py",
  });
  assert(r && r.hookSpecificOutput, "has output");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("Sub-agent Stop"), "has sub-agent stop header");
  assert(ctx.includes("coder"), "includes agent name");
});

// ── 9. PreCompact ──────────────────────────────────────────────────

test("PreCompact — saves state before compaction", () => {
  const r = runHook("on_pre_compact.js", {
    compaction: { reason: "token limit" },
  });
  assert(r && r.hookSpecificOutput, "has output");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("[Pre-Compact]"), "has pre-compact header");
});

// ── 10. PostCompact ────────────────────────────────────────────────

test("PostCompact — restores intent after compaction", () => {
  const r = runHook("on_post_compact.js", {});
  assert(r && r.hookSpecificOutput, "has output");
  const ctx = r.hookSpecificOutput ? r.hookSpecificOutput.additionalContext : "";
  assert(ctx.includes("[Post-Compact]"), "has post-compact header");
  assert(ctx.includes("Compaction completed"), "confirms compaction done");
});

// ── Summary ────────────────────────────────────────────────────────

console.log(`\n\n  ─────────────────────────────────────`);
console.log(`  Total: ${passes + failures}  |  ✅ ${passes}  |  ❌ ${failures}`);
console.log(`  ─────────────────────────────────────\n`);

process.exit(failures > 0 ? 1 : 0);