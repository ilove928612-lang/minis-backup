#!/usr/bin/env node
"use strict";

/**
 * Persistence tests — verify evidence state survives across
 * multiple ephemeral Python processes (the real Minis hook pattern).
 */

const { execSync } = require("node:child_process");
const path = require("node:path");
const os = require("node:os");

const SCRIPTS_DIR = path.resolve(__dirname, "..");
const PY_SCRIPT = path.join(SCRIPTS_DIR, "python", "hooks.py");
const CACHE_DIR = path.join(os.tmpdir(), "loop-engineering-persist-test");

const COMMON_ENV = {
  ...process.env,
  SKILL_DIR: path.resolve(SCRIPTS_DIR, ".."),
  LOOP_CACHE_DIR: CACHE_DIR,
};

function run(cmd, stdinData) {
  const opts = {
    input: stdinData ? JSON.stringify(stdinData) : undefined,
    env: COMMON_ENV,
    timeout: 10000,
    encoding: "utf-8",
  };
  return execSync(cmd, opts).trim();
}

function parse(out) {
  try { return JSON.parse(out); } catch { return {}; }
}

// Clean up
try {
  execSync(`rm -rf "${CACHE_DIR}"`, { env: COMMON_ENV });
} catch {}

let passes = 0, failures = 0;
function assert(cond, msg) {
  if (!cond) { console.error(`  ❌ FAIL: ${msg}`); failures++; }
  else passes++;
}
function test(name, fn) {
  console.log(`\n  ▶ ${name}`);
  try { fn(); } catch (e) { console.error(`  ❌ EXC: ${e.message}`); failures++; }
}

test("Write → same process read resolves stale", () => {
  const w = parse(run(`python3 "${PY_SCRIPT}" record-write --path /tmp/a.py --op file_write --success`));
  assert(w.ok, "write ok");
  // A successful write moves to verified, not unverified
  assert(w.verified >= 1, `verified ≥ 1 (got ${w.verified})`);
});

test("Read after write → stale cleared", () => {
  const r = parse(run(`python3 "${PY_SCRIPT}" record-read --path /tmp/a.py --op file_read`));
  assert(r.ok, "read ok");
  assert(r.verified >= 2, `verified ≥ 2 (got ${r.verified})`);
});

test("Cross-process state survives", () => {
  // Write in process A
  run(`python3 "${PY_SCRIPT}" record-write --path /tmp/b.py --op file_write --success`);
  // Summary in process B — should see the write from A
  const s = parse(run(`python3 "${PY_SCRIPT}" evidence-summary`));
  assert(s.ok, "summary ok");
  assert(s.verified_count >= 1, `verified_count ≥ 1 (got ${s.verified_count})`);
  assert(s.has_evidence, "has_evidence = true");
});

test("Failed write → stays unverified", () => {
  const w = parse(run(`python3 "${PY_SCRIPT}" record-write --path /tmp/fail.py --op file_write`));
  assert(w.ok, "write ok");
  assert(w.unverified >= 1, `unverified ≥ 1 (got ${w.unverified})`);
});

test("New-turn resets state", () => {
  const nt = parse(run(`python3 "${PY_SCRIPT}" new-turn`));
  assert(nt.ok, "new-turn ok");
  const s = parse(run(`python3 "${PY_SCRIPT}" evidence-summary`));
  assert(s.verified_count === 0, `verified_count = 0 after new-turn (got ${s.verified_count})`);
});

test("Post-new-turn write tracked fresh", () => {
  run(`python3 "${PY_SCRIPT}" record-write --path /tmp/c.py --op file_write --success`);
  const s = parse(run(`python3 "${PY_SCRIPT}" evidence-summary`));
  assert(s.verified_count >= 1, `verified_count ≥ 1 (got ${s.verified_count})`);
});

test("History survives across operations", () => {
  run(`python3 "${PY_SCRIPT}" record-read --path /tmp/d.txt --op file_read`);
  run(`python3 "${PY_SCRIPT}" record-write --path /tmp/e.txt --op shell_execute --success`);
  const s = parse(run(`python3 "${PY_SCRIPT}" evidence-summary`));
  assert(s.recent_ops && s.recent_ops.length >= 2,
    `recent_ops ≥ 2 (got ${s.recent_ops ? s.recent_ops.length : 0})`);
});

test("Context text injected", () => {
  const s = parse(run(`python3 "${PY_SCRIPT}" evidence-summary`));
  assert(s.context_text.includes("[Evidence State]"),
    `context_text has header (got: ${s.context_text})`);
  assert(s.context_text.includes("已验证"),
    `context_text has Chinese text`);
});

console.log(`\n\n  ─────────────────────────────────────`);
console.log(`  Total: ${passes + failures}  |  ✅ ${passes}  |  ❌ ${failures}`);
console.log(`  ─────────────────────────────────────\n`);
process.exit(failures > 0 ? 1 : 0);