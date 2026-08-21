#!/usr/bin/env node
"use strict";

/**
 * SessionStart — session initialization hook.
 * Reads cached intent/boundary, emits a session marker so downstream
 * hooks know which "turn" they belong to.
 */

const nodePath = require("node:path");
const { execFileSync } = require("node:child_process");
const { readHookInputAsync, emit, checkOnboarding, markOnboarded } = require("./_common.js");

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
    const pyOut = execFileSync("python3", [
      nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
      "get-intent",
    ], {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 5000,
    }).trim();
    return JSON.parse(pyOut);
  } catch {
    return null;
  }
}

async function main() {
  const payload = await readHookInputAsync();
  const sessionInfo = payload.session || payload.metadata || {};

  // ── Onboarding: first-time plugin guidance ──
  const onboard = checkOnboarding(cacheDir());
  let onboardingText = "";
  if (onboard.firstTime) {
    onboardingText = onboard.guidance;
    markOnboarded(cacheDir());
  }

  const intentData = readCachedIntent();
  let parts = [];
  parts.push(`Session ID: ${sessionInfo.sessionId || sessionInfo.id || "unknown"}`);
  parts.push(`Started: ${sessionInfo.timestamp || new Date().toISOString()}`);
  parts.push(`User: ${sessionInfo.user || "unknown"}`);

  if (intentData && intentData.intent) {
    parts.push("---");
    parts.push(`[Carried Intent] ${intentData.intent}`);
    if (intentData.boundary) parts.push(`[Carried Boundary] ${intentData.boundary}`);
    parts.push(`Turn #${(intentData.turn_count || 0) + 1}`);
  }

  // Load evidence state summary from previous session
  try {
    const pyOut = execFileSync("python3", [
      nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
      "evidence-summary",
    ], {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 5000,
    }).trim();
    const summary = JSON.parse(pyOut);
    if (summary.ok && summary.context_text) {
      parts.push("---");
      parts.push(summary.context_text);
    }
  } catch (e) { /* best-effort: failure is non-fatal */ }

  let additionalContext = `[Session Start]\n${parts.join("\n")}`;
  if (onboardingText) {
    additionalContext += `\n\n${onboardingText}`;
  }

  emit({
    continue: true,
    hookSpecificOutput: {
      hookEventName: "SessionStart",
      additionalContext,
    },
  });
}

main().catch(() => { emit({}); });