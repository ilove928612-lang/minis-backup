#!/usr/bin/env node
"use strict";

/**
 * SubagentStop — sub-agent completion hook.
 * Records sub-agent result and merges any file operations into
 * the parent evidence tracker.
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

function runPy(argv) {
  try {
    return execFileSync("python3", argv, {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 5000,
    }).trim();
  } catch {
    return "";
  }
}

async function main() {
  const payload = await readHookInputAsync();
  const subagent = payload.subagent || payload.agent || {};
  const result = payload.result || payload.output || payload.final_message || "";

  // Flush audit log
  runPy([
    nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
    "flush",
  ]);

  const parts = [];
  parts.push(`Sub-agent: ${subagent.name || subagent.label || "unknown"}`);
  parts.push(`Completed.`);
  if (result && typeof result === "string" && result.length > 0) {
    const summary = result.length > 200 ? result.substring(0, 200) + "..." : result;
    parts.push(`Output: ${summary}`);
  }

  emit({
    continue: true,
    hookSpecificOutput: {
      hookEventName: "SubagentStop",
      additionalContext: `[Sub-agent Stop]\n${parts.join("\n")}`,
    },
  });
}

main().catch(() => { emit({}); });