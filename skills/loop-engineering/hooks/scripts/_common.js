/**
 * Shared helpers for loop-engineering hook entrypoints.
 */
"use strict";

const path = require("node:path");
const fs = require("node:fs");

function addPluginScriptsToPath() {
  const pluginRoot = process.env.SKILL_DIR || path.resolve(__dirname, "..", "..");
  const scriptsDir = path.join(pluginRoot, "scripts");
  if (!module.paths.includes(scriptsDir)) {
    module.paths.unshift(scriptsDir);
  }
  return scriptsDir;
}

/**
 * Onboarding — first-time plugin enablement detection.
 * v2 writes a marker file to ~/.codex/evidence/.onboarded.
 * Minis equivalent: check for a marker in the cache dir.
 *
 * Returns { onboarded: bool, firstTime: bool, guidance: string|null }
 * If firstTime is true, the marker has NOT been seen yet — caller should
 * inject the guidance and call markOnboarded() afterwards.
 */
function _onboardMarker(cacheDir) {
  return path.join(cacheDir, ".onboarded");
}

function checkOnboarding(cacheDir) {
  const marker = _onboardMarker(cacheDir);
  const onboarded = fs.existsSync(marker);
  if (onboarded) {
    return { onboarded: true, firstTime: false, guidance: null };
  }
  return {
    onboarded: false,
    firstTime: true,
    guidance: `[Loop Engineering] First session detected.\n` +
      `  - Risk tiers: 0 (trivial) → 1 (standard) → 2 (high-risk)\n` +
      `  - Evidence tracking: file operations are verified across events\n` +
      `  - Hook echo protection: previous outputs are stripped from prompts\n` +
      `  - Edit command review: git/npm/rm/mv ops trigger over-engineering review\n` +
      `This message will not appear again.`,
  };
}

function markOnboarded(cacheDir) {
  try {
    const marker = _onboardMarker(cacheDir);
    fs.mkdirSync(path.dirname(marker), { recursive: true });
    fs.writeFileSync(marker, new Date().toISOString());
    return true;
  } catch {
    return false;
  }
}

/**
 * Strip previous hook echo output from user prompts.
 *
 * Prevents infinite recursion: if the model sees our hook's output in its
 * prompt (e.g. "[Current Task]", "[Evidence State]", "hook context:"),
 * it may re-invoke the same hooks, creating a loop.
 *
 * v2 uses _HOOK_ECHO_RE; this is the Minis port.
 * Two-pass: strip bracketed block headers + content lines, then standalone lines.
 */

// Bracketed block: [Header] line followed by content lines (# / - / — / ✏️ / 📖 / emoji)
const _HOOK_BLOCK_RE = new RegExp(
  "(?:^|[\\n\\r])" +
  "\\[(?:Current Task|Evidence|Evidence State|Post-Tool Verification|" +
  "Post-Tool|Session Start|Session End|Stop|Sub-agent Start|Sub-agent Stop|" +
  "Pre-Compact|Post-Compact|Edit Command Review|Carried Intent|Carried Boundary|" +
  "Restored Intent|Restored Boundary|Parent Intent|Parent Boundary|" +
  "Loop Engineering|SCOPE ENFORCEMENT|three-layer-loop)\\][^\\n\\r]*" +
  "(?:[\\n\\r](?:#\\s*[^\\n\\r]*|[-–—✏️📖]\\s*[^\\n\\r]*|✏️[^\\n\\r]*|📖[^\\n\\r]*|\\S[^\\n\\r]*))*",
  "gim"
);

// Standalone hook echo lines
const _HOOK_LINE_RE = new RegExp(
  "^\\s*(?:" +
  "[••]\\s*(?:UserPromptSubmit|PreToolUse|PostToolUse|" +
  "SessionStart|SessionEnd|Stop|SubagentStart|SubagentStop|" +
  "PreCompact|PostCompact)\\s*hook\\s*\\(completed\\)[^\\n\\r]*" +
  "|hook\\s+context:[^\\n\\r]*" +
  "|suggested\\s+skill:[^\\n\\r]*" +
  "|tier\\s*[012]:[^\\n\\r]*" +
  "|ponytail\\s+mode:[^\\n\\r]*" +
  "|auto-trigger\\s+@ponytail[^\\n\\r]*" +
  ")",
  "gim"
);

function stripHookEcho(text) {
  if (typeof text !== "string") return text;
  let cleaned = text.replace(_HOOK_BLOCK_RE, "");
  cleaned = cleaned.replace(_HOOK_LINE_RE, "");
  cleaned = cleaned.replace(/\n{3,}/g, "\n\n");
  return cleaned.trim();
}

function readHookInputAsync() {
  return new Promise((resolve) => {
    let data = "";
    let settled = false;
    const parse = () => { try { return data.trim() ? JSON.parse(data) : {}; } catch { return {}; } };
    const done = (val) => { if (settled) return; settled = true; clearTimeout(timer); resolve(val); };
    process.stdin.setEncoding("utf-8");
    process.stdin.on("data", (chunk) => (data += chunk));
    process.stdin.on("end", () => done(parse()));
    process.stdin.on("error", () => done({}));
    const timer = setTimeout(() => done(parse()), 3000);
    timer.unref();
  });
}

function emit(out) {
  process.stdout.write(JSON.stringify(out));
}

module.exports = {
  addPluginScriptsToPath,
  readHookInputAsync,
  emit,
  stripHookEcho,
  checkOnboarding,
  markOnboarded,
};