#!/usr/bin/env node
"use strict";

/**
 * Stop — user cancellation / interruption hook.
 * Emergency-save current state: preserve intent cache and evidence markers
 * so the session can be resumed without losing context.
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

async function main() {
  const payload = await readHookInputAsync();
  const reason = payload.reason || "user stopped";

  const pyBase = nodePath.join(skillRoot(), "hooks", "python", "hooks.py");

  // 1. Save evidence state + intent cache + audit log (all-in-one)
  try {
    execFileSync("python3", [pyBase, "save-all"], {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 5000,
    });
  } catch (e) { /* best-effort: failure is non-fatal */ }

  // 2. Read final intent for context
  let finalIntent = "";
  try {
    const intentRaw = execFileSync("python3", [pyBase, "get-intent"], {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 5000,
    }).trim();
    const intentData = JSON.parse(intentRaw);
    finalIntent = intentData.intent || "";
  } catch (e) { /* best-effort */ }

  const parts = [`[Stop] Session interrupted: ${reason}. State preserved for resume.`];
  if (finalIntent) {
    parts.push(`Final intent: ${finalIntent}`);
  }

  emit({
    continue: true,
    hookSpecificOutput: {
      hookEventName: "Stop",
      additionalContext: parts.join("\n"),
    },
  });
}

main().catch(() => { emit({}); });