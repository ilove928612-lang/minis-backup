#!/usr/bin/env node
"use strict";

const nodePath = require("node:path");
const { execFileSync } = require("node:child_process");
const { readHookInputAsync, emit, stripHookEcho } = require("./_common.js");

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

function runPython(argv) {
  try {
    return execFileSync("python3", argv, {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 15000,
    }).trim();
  } catch (e) {
    return "";
  }
}

async function main() {
  const payload = await readHookInputAsync();
  const prompt = stripHookEcho(payload.prompt || payload.user_prompt || "");
  if (!prompt.trim()) { emit({}); return; }

  const pyArgs = [
    nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
    "extract-intent",
  ];

  let result;
  try {
    const pyRun = require("node:child_process").execFileSync("python3", pyArgs, {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      input: JSON.stringify({ message: prompt }),
      encoding: "utf-8",
      timeout: 15000,
    }).trim();
    result = JSON.parse(pyRun);
  } catch (e) {
    result = { ok: false };
  }

  // Always try to get tier classification, even if intent extraction failed
  let tierContext = "";
  try {
    const classifyOut = execFileSync("python3", [
      nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
      "classify-intent",
    ], {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      input: JSON.stringify({ message: prompt }),
      encoding: "utf-8",
      timeout: 5000,
    }).trim();
    const classify = JSON.parse(classifyOut);
    if (classify.ok) {
      tierContext = `\n# Risk Tier: ${classify.tier} (${classify.tier_description})\n# Intent Type: ${classify.primary_intent} tags=[${classify.tags.join(", ")}]\n# Confidence: ${classify.confidence}`;
    }
  } catch (e) { /* best-effort */ }

  // Always run three-layer loop (never skip — user requires loop on every turn)
  let loopContext = "";
  try {
    const loopOut = execFileSync("python3", [
      nodePath.join(skillRoot(), "hooks", "python", "hooks.py"),
      "run-loop",
    ], {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      input: JSON.stringify({ message: prompt }),
      encoding: "utf-8",
      timeout: 15000,
    }).trim();
    if (loopOut) {
      const parsed = JSON.parse(loopOut);
      if (parsed.guidance && parsed.guidance.length) {
        loopContext = parsed.guidance.join("\n");
      }
    }
  } catch (e) { /* degrade gracefully */ }

  if (result.ok && result.intent) {
    const contextParts = [
      `[Current Task]`,
      `# Intent: ${result.intent}`,
      `# Boundary: ${result.boundary || "(none)"}`,
      tierContext,
      loopContext,
    ].filter(Boolean);
    emit({
      continue: true,
      hookSpecificOutput: {
        hookEventName: "UserPromptSubmit",
        additionalContext: contextParts.join("\n").trim(),
      },
    });
  } else if (tierContext || loopContext) {
    emit({
      continue: true,
      hookSpecificOutput: {
        hookEventName: "UserPromptSubmit",
        additionalContext: `[Current Task]\n# Intent: (unspecified)${tierContext}${loopContext}`.trim(),
      },
    });
  } else {
    emit({});
  }
}

main().catch(() => { emit({}); });
