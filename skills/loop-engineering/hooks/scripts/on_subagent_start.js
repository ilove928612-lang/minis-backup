#!/usr/bin/env node
"use strict";

/**
 * SubagentStart — sub-agent launch hook.
 * Passes parent intent and boundary to the child so it stays in scope.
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

function readCachedIntent() {
  try {
    const out = execFileSync("python3", [
      nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
      "get-intent",
    ], {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 5000,
    }).trim();
    return JSON.parse(out);
  } catch {
    return null;
  }
}

async function main() {
  const payload = await readHookInputAsync();
  const subagent = payload.subagent || payload.agent || {};

  const intentData = readCachedIntent();
  const parts = [];
  parts.push(`Sub-agent: ${subagent.name || subagent.label || "unknown"}`);
  parts.push(`Task: ${subagent.task || subagent.message || "(delegated)"}`);

  if (intentData && intentData.intent) {
    parts.push("---");
    parts.push(`[Parent Intent] ${intentData.intent}`);
    if (intentData.boundary) parts.push(`[Parent Boundary] ${intentData.boundary}`);
  }

  emit({
    continue: true,
    hookSpecificOutput: {
      hookEventName: "SubagentStart",
      additionalContext: `[Sub-agent Start]\n${parts.join("\n")}`,
    },
  });
}

main().catch(() => { emit({}); });