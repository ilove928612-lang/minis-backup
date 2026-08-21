#!/usr/bin/env node
"use strict";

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

function runPython(argv, stdinData) {
  try {
    const opts = {
      cwd: skillRoot(),
      env: { ...process.env, LOOP_CACHE_DIR: cacheDir() },
      encoding: "utf-8",
      timeout: 10000,
    };
    if (stdinData !== undefined) opts.input = JSON.stringify(stdinData);
    return execFileSync("python3", argv, opts).trim();
  } catch (e) {
    return "";
  }
}

function extractPathFromArgs(args) {
  if (!args || typeof args !== "object") return "";
  const candidates = ["path", "file_path", "filename", "dst", "dest", "destination", "url"];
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

  if (toolLower.includes("file_write") || toolLower === "write") {
    return extractPathFromArgs(args);
  }
  if (toolLower.includes("file_read") || toolLower === "read") {
    return extractPathFromArgs(args);
  }
  if (toolLower.includes("file_edit")) {
    return extractPathFromArgs(args);
  }
  if (toolLower === "shell_execute") {
    const cmd = args.command || args.cmd || "";
    if (typeof cmd === "string") {
      // Match quoted paths first: '"/tmp/foo.txt"' or "'/tmp/foo.txt'"
      const quoteMatch = cmd.match(/["']([^"'\s]+\.?\w+)(?:["']|$)/);
      if (quoteMatch) return quoteMatch[1];
      // Then unquoted absolute/relative paths: "/tmp/foo.txt" or "./foo.txt" or "foo.txt"
      const absMatch = cmd.match(/(?:^|\s)(\/[\w\-./+]+(?:\.?\w+)?)(?:\s|$)/);
      if (absMatch) return absMatch[1];
      const relMatch = cmd.match(/(?:^|\s)(\.\.?\/[\w\-./+]+(?:\.?\w+)?)(?:\s|$)/);
      if (relMatch) return relMatch[1];
    }
  }
  if (toolLower.includes("browser_use") || toolLower.includes("fetch")) {
    const url = args.url || "";
    if (typeof url === "string" && url.length > 0) return url;
  }
  return extractPathFromArgs(args);
}

async function main() {
  const payload = await readHookInputAsync();
  const calls = payload.calls || payload.tool_calls || [];
  if (!Array.isArray(calls) || calls.length === 0) { emit({}); return; }

  const pyBase = nodePath.join(skillRoot(), "hooks", "python", "hooks.py");
  let parts = [];

  for (const call of calls) {
    const path = extractPathFromCall(call);
    const tool = call.tool || call.name || "unknown";
    const args = call.args || {};
    const action = args.action || "";
    const toolLower = (tool + action).toLowerCase();

    if (!path) continue;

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

    let result = "";
    // Pre-tool: only record reads (writes are speculative and handled by post_tool)
    if (isWrite) {
      // Record write intent only — actual success/failure is recorded by post_tool
      result = runPython([pyBase, "record-write", "--path", path, "--op", tool]);
    } else if (isRead) {
      result = runPython([pyBase, "record-read", "--path", path, "--op", tool]);
    } else {
      continue;
    }

    try {
      const r = JSON.parse(result);
      if (r && r.ok) {
        const verb = isWrite ? "写" : "读";
        parts.push(`- ${verb} ${path} (${tool})`);
      }
    } catch (e) { /* best-effort: JSON parse failure is non-fatal */ }
  }

  if (parts.length > 0) {
    // Get evidence state summary for context injection
    let summaryText = "";
    try {
      const summaryOut = runPython([pyBase, "evidence-summary"]);
      const summary = JSON.parse(summaryOut);
      if (summary.ok && summary.context_text) {
        summaryText = summary.context_text;
      }
    } catch (e) { /* best-effort: evidence summary failure is non-fatal */ }

    emit({
      continue: true,
      hookSpecificOutput: {
        hookEventName: "PreToolUse",
        additionalContext: `[Evidence] 本轮已追踪 ${parts.length} 个文件操作:\n${parts.join("\n")}\n${summaryText}`.trim(),
      },
    });
  } else {
    emit({});
  }
}

main().catch(() => { emit({}); });