#!/usr/bin/env node
"use strict";

/**
 * PostToolUse — post-tool-execution hook.
 * After tools return results, updates the evidence tracker with
 * actual outcomes (success/failure) and injects status into the
 * model's next context so it knows what actually happened.
 */

const nodePath = require("node:path");
const { execFileSync } = require("node:child_process");
const { readHookInputAsync, emit } = require("./_common.js");

function skillRoot() {
  const envRoot = process.env.SKILL_DIR;
  if (envRoot) return envRoot;
  return nodePath.resolve(__dirname, "..", "..");
}

function cacheDir() {
  const d = process.env.LOOP_CACHE_DIR;
  if (d) return d;
  const base = process.env.TMPDIR || require("node:os").tmpdir();
  return nodePath.join(base, "loop-engineering");
}

function runPy(argv, stdinData) {
  try {
    const opts = {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 10000,
    };
    if (stdinData !== undefined) opts.input = JSON.stringify(stdinData);
    return execFileSync("python3", argv, opts).trim();
  } catch {
    return "";
  }
}

function extractPathFromArgs(args) {
  if (!args || typeof args !== "object") return "";
  const candidates = ["path", "file_path", "filename", "dst", "dest", "destination"];
  for (const k of candidates) {
    if (typeof args[k] === "string" && args[k].length > 0) return args[k];
  }
  return "";
}

function extractPathFromCall(call) {
  if (!call || typeof call !== "object") return "";
  const tool = call.tool || call.name || "";
  const args = call.args || {};
  const toolLower = (tool || "").toLowerCase();

  if (toolLower.includes("file_write") || toolLower.includes("file_read") || toolLower.includes("file_edit")) {
    return extractPathFromArgs(args);
  }
  if (toolLower === "shell_execute") {
    const cmd = args.command || args.cmd || "";
    if (typeof cmd === "string") {
      // Match quoted paths first
      const quoteMatch = cmd.match(/["']([^"'\s]+\.?\w+)(?:["']|$)/);
      if (quoteMatch) return quoteMatch[1];
      // Then unquoted absolute/relative paths
      const absMatch = cmd.match(/(?:^|\s)(\/[\w\-./+]+(?:\.?\w+)?)(?:\s|$)/);
      if (absMatch) return absMatch[1];
      const relMatch = cmd.match(/(?:^|\s)(\.\.?\/[\w\-./+]+(?:\.?\w+)?)(?:\s|$)/);
      if (relMatch) return relMatch[1];
    }
  }
  return extractPathFromArgs(args);
}

function extractResult(payload) {
  // Support multiple result shapes
  const results = payload.results || payload.tool_results || payload.output || payload.outputs || [];
  if (!Array.isArray(results)) {
    return Array.isArray(payload) ? payload : [];
  }
  return results;
}

/**
 * v2-style edit-command detection.
 * Flags file-modifying shell commands for post-hoc review.
 * IMPORTANT: checks[] must cover every operation _EDIT_CMD_RE matches.
 */
const _EDIT_CMD_RE = new RegExp(
  "apply_patch|" +
  "git\\s+(add|commit|merge|rebase|cherry-pick|checkout\\s+-b)|" +
  "npm\\s+(install|run\\s+build)|" +
  "pnpm\\s+(add|build)|" +
  "yarn\\s+add|" +
  "pip\\s+install|" +
  "cargo\\s+(add|build)|" +
  "(?:^|\\s)(?:tee\\s+\\S+\\s*[<>]|cat\\s+>|echo\\s+.*>\\s*|printf\\s+.*>\\s*)|" +
  "mv\\s+|cp\\s+|rm\\s+|mkdir\\s+|" +
  "(?:^|(?<=[^A-Za-z0-9_]))(?:make|cmake|gcc|g\\+\\+)(?:$|(?=[^A-Za-z0-9_]))",
  "i"
);

function detectEditCommand(command) {
  if (typeof command !== "string") return null;
  if (!_EDIT_CMD_RE.test(command)) return null;

  // Extract which operation was detected
  // Every entry here MUST correspond to a branch in _EDIT_CMD_RE above.
  const checks = [
    [/apply_patch/i, "apply_patch"],
    [/git\s+add/i, "git add"],
    [/git\s+commit/i, "git commit"],
    [/git\s+merge/i, "git merge"],
    [/git\s+rebase/i, "git rebase"],
    [/git\s+checkout\s+-b/i, "git checkout"],
    [/npm\s+install/i, "npm install"],
    [/npm\s+run\s+build/i, "npm run build"],
    [/pnpm\s+add/i, "pnpm add"],
    [/pnpm\s+build/i, "pnpm build"],
    [/yarn\s+add/i, "yarn add"],
    [/pip\s+install/i, "pip install"],
    [/cargo\s+add/i, "cargo add"],
    [/cargo\s+build/i, "cargo build"],
    [/rm\s+/i, "rm"],
    [/mv\s+/i, "mv"],
    [/cp\s+/i, "cp"],
    [/mkdir\s+/i, "mkdir"],
    [/(?:^|\s)(make|cmake|gcc|g\+\+)(?:\s|$)/i, "build"],
    [/(?:tee\s+\S+\s*[<>]|cat\s+>|echo\s+>|printf\s+.*>)/i, "redirect"],
  ];
  const ops = [];
  for (const [pat, label] of checks) {
    if (pat.test(command)) ops.push(label);
  }
  return { operations: ops, command: command.substring(0, 200) };
}

async function main() {
  const payload = await readHookInputAsync();
  const calls = payload.calls || payload.tool_calls || [];
  const results = extractResult(payload);

  if (!Array.isArray(calls) || calls.length === 0) {
    emit({});
    return;
  }

  const pyBase = nodePath.join(skillRoot(), "hooks", "python", "hooks.py");
  let verifyCalls = [];
  let parts = [];
  let editCommandReviews = [];

  for (let i = 0; i < calls.length; i++) {
    const call = calls[i];
    const result = results[i];
    const tool = call.tool || call.name || "unknown";
    const args = call.args || {};
    const path = extractPathFromCall(call);
    const toolLower = (tool || "").toLowerCase();

    // v2-style: always check shell commands for file-modifying operations,
    // even if path extraction failed (e.g. "git commit -m 'fix'")
    const cmd = args.command || args.cmd || "";
    const editDetect = detectEditCommand(cmd);
    if (editDetect) {
      editCommandReviews.push(editDetect);
    }

    if (!path) continue;

    // Determine success from result
    let success = true;
    let statusText = "ok";
    if (result) {
      if (typeof result === "string") {
        const lower = result.toLowerCase();
        if (lower.includes("error") || lower.includes("failed") || lower.includes("denied")) {
          success = false;
          statusText = "error";
        }
      } else if (typeof result === "object") {
        if (result.exit_code && result.exit_code !== 0) {
          success = false;
          statusText = `exit_code=${result.exit_code}`;
        } else if (result.success === false) {
          success = false;
          statusText = "failed";
        } else if (result.success === true) {
          statusText = "ok";
        }
      }
    }

    // Determine read/write
    const isWrite = toolLower.includes("write")
      || toolLower.includes("edit")
      || toolLower.includes("shell")
      || toolLower.includes("fetch")
      || toolLower.includes("save")
      || toolLower.includes("create")
      || toolLower.includes("update")
      || toolLower.includes("delete");
    const isRead = toolLower.includes("read")
      || toolLower.includes("get_text")
      || toolLower.includes("get_readable")
      || toolLower.includes("screenshot")
      || toolLower.includes("view")
      || toolLower.includes("inspect")
      || toolLower.includes("list");

    if (isWrite) {
      runPy([pyBase, "record-write", "--path", path, "--op", tool, success ? "--success" : ""]);
      parts.push(`✏️ ${path} (${tool}) → ${statusText}`);
      verifyCalls.push({ tool, path, success });
    } else if (isRead) {
      runPy([pyBase, "record-read", "--path", path, "--op", tool]);
      parts.push(`📖 ${path} (${tool}) → ${statusText}`);
    }
  }

  if (verifyCalls.length > 0) {
    runPy([pyBase, "verify-evidence"], verifyCalls);
  }

  if (parts.length > 0 || editCommandReviews.length > 0) {
    // Get evidence state summary
    let summaryText = "";
    if (parts.length > 0) {
      try {
        const summaryOut = runPy([pyBase, "evidence-summary"]);
        const summary = JSON.parse(summaryOut);
        if (summary.ok && summary.context_text) {
          summaryText = summary.context_text;
        }
      } catch (e) {
        // Evidence summary is best-effort; failure shouldn't break the post-tool hook
      }
    }

    emit({
      continue: true,
      hookSpecificOutput: {
        hookEventName: "PostToolUse",
        additionalContext: buildPostToolContext(parts, summaryText, editCommandReviews),
      },
    });
  } else {
    emit({});
  }
}

function buildPostToolContext(parts, summaryText, editReviews) {
  const lines = [];
  if (parts.length > 0) {
    lines.push(`[Post-Tool Verification] ${parts.length} operation(s) verified:`);
    lines.push(parts.join("\n"));
  }
  if (editReviews.length > 0) {
    lines.push("");
    lines.push("[Edit Command Review] File-modifying operations detected — review for over-engineering:");
    for (const r of editReviews) {
      lines.push(`- ops=[${r.operations.join(", ")}] cmd=${r.command}`);
    }
  }
  if (summaryText) {
    lines.push("");
    lines.push(summaryText);
  }
  return lines.join("\n").trim();
}

main().catch(() => { emit({}); });