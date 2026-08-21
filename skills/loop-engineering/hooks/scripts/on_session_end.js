#!/usr/bin/env node
"use strict";

/**
 * SessionEnd — session termination hook.
 * Performs final audit: collects evidence status, outputs audit summary,
 * flushes audit log.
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
    return JSON.parse(execFileSync("python3", argv, opts).trim());
  } catch {
    return { ok: false };
  }
}

async function main() {
  const payload = await readHookInputAsync();

  // Flush audit log
  const flushRes = runPy([
    nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
    "flush",
  ]);

  // Get final intent state
  const intentRes = runPy([
    nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
    "get-intent",
  ]);

  const parts = [];
  parts.push("Session ended.");
  if (intentRes && intentRes.intent) {
    parts.push(`Final Intent: ${intentRes.intent}`);
    parts.push(`Total turns: ${intentRes.turn_count || "?"}`);
  }
  if (flushRes && flushRes.ok) {
    parts.push("Audit log flushed.");
  }

  emit({
    continue: true,
    hookSpecificOutput: {
      hookEventName: "SessionEnd",
      additionalContext: `[Session End]\n${parts.join("\n")}`,
    },
  });
}

main().catch(() => { emit({}); });