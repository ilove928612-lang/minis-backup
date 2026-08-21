#!/usr/bin/env node
"use strict";

/**
 * PostCompact — post-compaction hook.
 * Restores intent/evidence context after conversation compaction so
 * the model retains awareness of the original task and boundaries.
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

  const intentData = readCachedIntent();
  const parts = [];
  parts.push("Compaction completed. Restoring context.");

  if (intentData && intentData.intent) {
    parts.push("---");
    parts.push(`[Restored Intent] ${intentData.intent}`);
    if (intentData.boundary) parts.push(`[Restored Boundary] ${intentData.boundary}`);
    parts.push(`Total turns so far: ${intentData.turn_count || "?"}`);
    parts.push("Continue from where you left off. Do not restart the task.");
  }

  emit({
    continue: true,
    hookSpecificOutput: {
      hookEventName: "PostCompact",
      additionalContext: `[Post-Compact]\n${parts.join("\n")}`,
    },
  });
}

main().catch(() => { emit({}); });