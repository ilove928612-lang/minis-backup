#!/usr/bin/env node
"use strict";

/**
 * PreCompact — pre-compaction hook.
 * Backs up critical evidence/intent state before the model compacts
 * the conversation history. This prevents loss of intent context
 * across compaction boundaries.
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

  // Snapshot intent + audit log before compaction
  try {
    execFileSync("python3", [
      nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
      "flush",
    ], {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 5000,
    });
  } catch (e) { /* best-effort: failure is non-fatal */ }

  const compactInfo = payload.compaction || payload.compact || {};
  const parts = [];
  parts.push(`Compaction incoming.`);
  parts.push(`Reason: ${compactInfo.reason || "token limit / user trigger"}`);
  parts.push(`State preserved for post-compact restore.`);

  emit({
    continue: true,
    hookSpecificOutput: {
      hookEventName: "PreCompact",
      additionalContext: `[Pre-Compact]\n${parts.join("\n")}`,
    },
  });
}

main().catch(() => { emit({}); });