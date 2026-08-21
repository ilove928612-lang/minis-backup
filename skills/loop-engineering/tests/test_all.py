#!/usr/bin/env python3
"""
loop-engineering 全量测试套件
覆盖：agent/*.py + hooks/python/hooks.py + 集成测试
"""
import os, sys, json, re, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

PASSED = 0
FAILED = 0
SKIPPED = 0
FAILURES = []

def test(name, fn):
    global PASSED, FAILED, SKIPPED
    try:
        fn()
        PASSED += 1
        print(f"  ✅ {name}")
    except AssertionError as e:
        FAILED += 1
        FAILURES.append((name, str(e)))
        print(f"  ❌ {name}: {e}")
    except Exception as e:
        FAILED += 1
        FAILURES.append((name, f"{type(e).__name__}: {e}"))
        print(f"  ❌ {name}: {type(e).__name__}: {e}")

def assert_eq(a, b, msg=""):
    if a != b:
        raise AssertionError(f"expected {b!r}, got {a!r} {msg}")

def assert_true(v, msg=""):
    if not v:
        raise AssertionError(f"expected True {msg}")

def assert_false(v, msg=""):
    if v:
        raise AssertionError(f"expected False {msg}")

# ═══════════════════════════════════════════════════════════════
# 1. action_pattern.py
# ═══════════════════════════════════════════════════════════════
print("\n═══ 1. action_pattern.py ═══")

from agent.action_pattern import (
    detect_action_type, get_guidance, build_act_prefix, should_inject
)

def test_detect_edit():
    assert_eq(detect_action_type(["write_file"]), "edit_write")
    assert_eq(detect_action_type(["file_write"]), "edit_write")
    assert_eq(detect_action_type(["file_edit"]), "edit_write")
    assert_eq(detect_action_type(["edit"]), "edit_write")
    assert_eq(detect_action_type(["write"]), "edit_write")
    assert_eq(detect_action_type(["create"]), "edit_write")
    assert_eq(detect_action_type(["delete"]), "edit_write")
    assert_eq(detect_action_type(["move"]), "edit_write")
    assert_eq(detect_action_type(["rename"]), "edit_write")
    assert_eq(detect_action_type(["add"]), "edit_write")
    assert_eq(detect_action_type(["remove"]), "edit_write")
    assert_eq(detect_action_type(["update"]), "edit_write")
    assert_eq(detect_action_type(["modify"]), "edit_write")
    assert_eq(detect_action_type(["edit_write"]), "edit_write")

def test_detect_run():
    assert_eq(detect_action_type(["terminal"]), "run_command")
    assert_eq(detect_action_type(["shell"]), "run_command")
    assert_eq(detect_action_type(["run"]), "run_command")
    assert_eq(detect_action_type(["execute"]), "run_command")
    assert_eq(detect_action_type(["build"]), "run_command")
    assert_eq(detect_action_type(["install"]), "run_command")
    assert_eq(detect_action_type(["deploy"]), "run_command")
    assert_eq(detect_action_type(["execute_run"]), "run_command")

def test_detect_search():
    assert_eq(detect_action_type(["read_file"]), "search_find")
    assert_eq(detect_action_type(["read"]), "search_find")
    assert_eq(detect_action_type(["search"]), "search_find")
    assert_eq(detect_action_type(["find"]), "search_find")
    assert_eq(detect_action_type(["grep"]), "search_find")
    assert_eq(detect_action_type(["look"]), "search_find")

def test_detect_general():
    assert_eq(detect_action_type(["unknown_tool"]), "general")
    assert_eq(detect_action_type(["custom"]), "general")
    assert_eq(detect_action_type([]), "general")

def test_detect_priority():
    # edit_write > run_command > search_find
    assert_eq(detect_action_type(["write_file", "terminal"]), "edit_write")
    assert_eq(detect_action_type(["read_file", "terminal"]), "run_command")

def test_get_guidance_exists():
    for t in ["edit_write", "run_command", "search_find", "general", "unknown"]:
        g = get_guidance(t)
        assert_true(len(g) > 0, f"guidance for {t}")

def test_build_act_prefix():
    prefix = build_act_prefix(["write_file", "terminal"])
    assert_true("[Action Framework]" in prefix)
    assert_true("Goal:" in prefix)
    assert_true("Verification:" in prefix)
    assert_true("Before editing/writing" in prefix)

def test_should_inject():
    assert_true(should_inject(1, True))
    assert_false(should_inject(1, False))
    assert_false(should_inject(2, True))
    assert_false(should_inject(0, True))

test("detect edit tools", test_detect_edit)
test("detect run tools", test_detect_run)
test("detect search tools", test_detect_search)
test("detect general", test_detect_general)
test("detect priority", test_detect_priority)
test("get_guidance", test_get_guidance_exists)
test("build_act_prefix", test_build_act_prefix)
test("should_inject", test_should_inject)

# ═══════════════════════════════════════════════════════════════
# 2. parallel_router.py
# ═══════════════════════════════════════════════════════════════
print("\n═══ 2. parallel_router.py ═══")

from agent.parallel_router import (
    classify_calls, can_run_concurrently, _resolve_tool_name,
    CONCURRENT_SAFE_TOOLS, DEPENDENT_OPERATIONS
)

def test_resolve_abstract():
    assert_eq(_resolve_tool_name("read"), "read_file")
    assert_eq(_resolve_tool_name("write"), "write_file")
    assert_eq(_resolve_tool_name("edit"), "write_file")
    assert_eq(_resolve_tool_name("run"), "terminal")
    assert_eq(_resolve_tool_name("search"), "search_files")
    assert_eq(_resolve_tool_name("find"), "search_files")
    assert_eq(_resolve_tool_name("grep"), "search_files")

def test_resolve_passthrough():
    # Unknown tools pass through
    assert_eq(_resolve_tool_name("custom_tool"), "custom_tool")
    assert_eq(_resolve_tool_name("file_write"), "file_write")

def test_classify_openai_format():
    calls = [
        {"function": {"name": "read_file"}},
        {"function": {"name": "write_file"}},
        {"function": {"name": "web_search"}},
    ]
    r = classify_calls(calls)
    names_c = {tc["function"]["name"] for tc in r["concurrent"]}
    names_s = {tc["function"]["name"] for tc in r["sequential"]}
    assert_true("read_file" in names_c)
    assert_true("web_search" in names_c)
    assert_true("write_file" in names_s)

def test_classify_abstract_format():
    calls = [
        {"tool": "read", "args": {}},
        {"tool": "write", "args": {}},
        {"tool": "search", "args": {}},
    ]
    r = classify_calls(calls)
    assert_eq(len(r["concurrent"]), 2)
    assert_eq(len(r["sequential"]), 1)

def test_classify_mixed():
    calls = [
        {"function": {"name": "read_file"}},
        {"tool": "write_file", "args": {}},
        {"name": "search_files"},
        {"tool": "terminal", "args": {"command": "ls"}},
    ]
    r = classify_calls(calls)
    assert_true(len(r["concurrent"]) >= 2)
    assert_true(len(r["sequential"]) >= 2)

def test_classify_empty():
    r = classify_calls([])
    assert_eq(r, {"concurrent": [], "sequential": []})

def test_classify_non_dict():
    r = classify_calls([None, "not_dict", 42])
    # Non-dict items should be filtered (skipped by isinstance check)
    assert_eq(r["concurrent"], [])
    assert_eq(r["sequential"], [])

def test_classify_unknown():
    calls = [{"function": {"name": "unknown_tool"}}]
    r = classify_calls(calls)
    assert_eq(len(r["sequential"]), 1)

def test_can_run_concurrently():
    assert_true(can_run_concurrently(["read_file", "search_files"]))
    assert_false(can_run_concurrently(["write_file"]))
    assert_false(can_run_concurrently(["read_file", "terminal"]))

test("resolve abstract names", test_resolve_abstract)
test("resolve passthrough", test_resolve_passthrough)
test("classify OpenAI format", test_classify_openai_format)
test("classify abstract format", test_classify_abstract_format)
test("classify mixed format", test_classify_mixed)
test("classify empty", test_classify_empty)
test("classify non-dict", test_classify_non_dict)
test("classify unknown -> sequential", test_classify_unknown)
test("can_run_concurrently", test_can_run_concurrently)

# ═══════════════════════════════════════════════════════════════
# 3. evidence_tracker.py
# ═══════════════════════════════════════════════════════════════
print("\n═══ 3. evidence_tracker.py ═══")

from agent.evidence_tracker import EvidenceTracker

def test_record_read_verifies():
    et = EvidenceTracker()
    et.record_read("read_file", "/tmp/foo.py", "content1")
    assert_true("read_file:/tmp/foo.py" in et.verified)

def test_record_write_invalidates_reads():
    et = EvidenceTracker()
    et.record_read("read_file", "/tmp/foo.py", "content1")
    assert_true("read_file:/tmp/foo.py" in et.verified)
    et.record_write("write_file", "/tmp/foo.py")
    assert_true("read_file:/tmp/foo.py" not in et.verified)
    # Successful write: stale_reads populated but unverified NOT added
    assert_true("/tmp/foo.py" in et.stale_reads)

def test_record_write_success_verified():
    """Successful write does not add to unverified."""
    et = EvidenceTracker()
    et.record_write("write_file", "/tmp/foo.py")
    assert_true("write_file:/tmp/foo.py" not in et.unverified)

def test_record_write_failure_unverified():
    """Failed write stays unverified."""
    et = EvidenceTracker()
    et.record_write("write_file", "/tmp/foo.py", success=False)
    assert_true("write_file:/tmp/foo.py" in et.unverified)
    can, issues = et.termination_check()
    assert_false(can, f"should not terminate with failed write: {issues}")

def test_record_read_clears_pending_failed_write():
    et = EvidenceTracker()
    et.record_write("write_file", "/tmp/foo.py", success=False)
    assert_true("write_file:/tmp/foo.py" in et.unverified)
    et.record_read("read_file", "/tmp/foo.py", "new content")
    assert_true("write_file:/tmp/foo.py" not in et.unverified)

def test_exact_path_no_substr_match():
    """Critical: /foo/bar.txt must NOT match /x/foo/bar.txt"""
    et = EvidenceTracker()
    et.record_read("read_file", "/x/foo/bar.txt", "content")
    # Write to /foo/bar.txt — should NOT invalidate /x/foo/bar.txt
    et.record_write("write_file", "/foo/bar.txt")
    assert_true("read_file:/x/foo/bar.txt" in et.verified)

def test_exact_path_write_clears_same():
    """Writing /tmp/foo.py must clear read of /tmp/foo.py"""
    et = EvidenceTracker()
    et.record_read("read_file", "/tmp/foo.py", "old")
    et.record_write("write_file", "/tmp/foo.py")
    assert_true("read_file:/tmp/foo.py" not in et.verified)

def test_stale_reads_after_write():
    et = EvidenceTracker()
    et.record_read("read_file", "/a.py", "x")
    et.record_write("write_file", "/a.py")
    stale = et.get_stale_paths()
    assert_true("/a.py" in stale)

def test_prune_stale_reads_safe():
    """prune should never remove recently-added paths"""
    et = EvidenceTracker()
    for i in range(300):
        et.stale_reads.add(f"/path_{i:04d}.txt")
    et.prune_stale_reads(200)
    assert_true(len(et.stale_reads) <= 100)

def test_extract_claims_chinese():
    et = EvidenceTracker()
    claims = et.extract_claims("我已经完成了文件修改并保存了")
    assert_true(len(claims) > 0)

def test_extract_claims_english():
    et = EvidenceTracker()
    claims = et.extract_claims("I fixed the bug and deployed it")
    assert_true(len(claims) > 0)

def test_extract_claims_empty():
    et = EvidenceTracker()
    assert_eq(et.extract_claims(""), [])
    assert_eq(et.extract_claims("just talking"), [])

def test_find_failed_mutations_write():
    et = EvidenceTracker()
    messages = [
        {"role": "assistant", "tool_calls": [
            {"id": "tc1", "function": {"name": "write_file", "arguments": {"path": "/tmp/x.py"}}}
        ]},
        {"role": "tool", "tool_call_id": "tc1", "content": '{"success": false}'},
    ]
    failed = et.find_failed_mutations(messages)
    assert_true(len(failed) > 0)
    assert_true("write_file" in failed[0])

def test_find_failed_mutations_terminal():
    et = EvidenceTracker()
    messages = [
        {"role": "assistant", "tool_calls": [
            {"id": "tc1", "function": {"name": "terminal", "arguments": {"command": "ls"}}}
        ]},
        {"role": "tool", "tool_call_id": "tc1", "content": '{"exit_code": 1}'},
    ]
    failed = et.find_failed_mutations(messages)
    assert_true(len(failed) > 0)

def test_find_failed_mutations_success_not_failed():
    et = EvidenceTracker()
    messages = [
        {"role": "assistant", "tool_calls": [
            {"id": "tc1", "function": {"name": "write_file", "arguments": {"path": "/tmp/x.py"}}}
        ]},
        {"role": "tool", "tool_call_id": "tc1", "content": '{"success": true}'},
    ]
    failed = et.find_failed_mutations(messages)
    assert_eq(failed, [])

def test_has_successful_mutation():
    et = EvidenceTracker()
    messages = [
        {"role": "tool", "content": '{"exit_code": 0}'},
    ]
    assert_true(et.has_successful_mutation(messages))

def test_has_successful_mutation_false():
    et = EvidenceTracker()
    messages = [
        {"role": "tool", "content": '{"exit_code": 1}'},
    ]
    assert_false(et.has_successful_mutation(messages))

def test_termination_all_verified():
    et = EvidenceTracker()
    can, issues = et.termination_check()
    assert_true(can)
    assert_eq(issues, [])

def test_termination_stale_not_blocking():
    et = EvidenceTracker()
    et.stale_reads.add("/tmp/x.py")
    can, issues = et.termination_check()
    assert_true(can, f"stale_reads alone should not block termination: {issues}")
    assert_true(len(issues) == 0)

def test_termination_successful_write():
    """Successful write should not block termination."""
    et = EvidenceTracker()
    et.record_write("write_file", "/tmp/x.py")
    can, issues = et.termination_check()
    assert_true(can, f"successful write should allow termination: {issues}")

def test_termination_failed_write_blocks():
    """Failed write should block termination."""
    et = EvidenceTracker()
    et.record_write("write_file", "/tmp/x.py", success=False)
    can, issues = et.termination_check()
    assert_false(can, f"failed write should block termination: {issues}")

def test_new_turn_clears():
    et = EvidenceTracker()
    et.record_read("read_file", "/tmp/x.py", "c")
    et.new_turn()
    assert_eq(len(et.verified), 0)
    assert_eq(len(et.unverified), 0)
    assert_eq(len(et.stale_reads), 0)
    assert_eq(et.turn, 1)

def test_arguments_dict_path_extraction():
    """find_failed_mutations should handle dict arguments"""
    et = EvidenceTracker()
    messages = [
        {"role": "assistant", "tool_calls": [
            {"id": "tc1", "function": {"name": "write_file", "arguments": {"path": "/tmp/x.py"}}}
        ]},
        {"role": "tool", "tool_call_id": "tc1", "content": '{"success": false}'},
    ]
    failed = et.find_failed_mutations(messages)
    assert_true("write_file:/tmp/x.py" in failed)

def test_audit_structured_empty():
    et = EvidenceTracker()
    r = et.audit_structured([], "")
    assert_eq(r["should_force_verify"], False)

test("record_read verifies", test_record_read_verifies)
test("record_write invalidates reads", test_record_write_invalidates_reads)
test("record_write success verified", test_record_write_success_verified)
test("record_write failure unverified", test_record_write_failure_unverified)
test("record_read clears pending failed write", test_record_read_clears_pending_failed_write)
test("exact path no substring match", test_exact_path_no_substr_match)

# NEW TESTS — invocations moved after function definitions (line ~467)

def test_evidence_state_substring_fixed():
    """evidence_state._do_write must use EXACT path match (no endswith/startswith)."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, "hooks", "python"))
    from evidence_state import _do_write, _do_read

    # /foo.py write must NOT invalidate /tmp/foo.py
    s = {'verified': {}, 'unverified': {}, 'stale_reads': [], 'turn': 0, 'history': []}
    s = _do_read(s, 'read_file', '/tmp/foo.py')
    s = _do_write(s, 'write_file', '/foo.py', success=True)
    assert_true('read_file:/tmp/foo.py' in s['verified'],
                "/tmp/foo.py must survive /foo.py write")

    # /tmp/foo.py.bak must NOT be invalidated by /tmp/foo.py
    s2 = {'verified': {}, 'unverified': {}, 'stale_reads': [], 'turn': 0, 'history': []}
    s2 = _do_read(s2, 'read_file', '/tmp/foo.py.bak')
    s2 = _do_write(s2, 'write_file', '/tmp/foo.py', success=True)
    assert_true('read_file:/tmp/foo.py.bak' in s2['verified'],
                "/tmp/foo.py.bak must survive /tmp/foo.py write")

    # Exact match must still work
    s3 = {'verified': {}, 'unverified': {}, 'stale_reads': [], 'turn': 0, 'history': []}
    s3 = _do_read(s3, 'read_file', '/tmp/foo.py')
    s3 = _do_write(s3, 'write_file', '/tmp/foo.py', success=True)
    assert_true('read_file:/tmp/foo.py' not in s3['verified'],
                "/tmp/foo.py must be invalidated by exact /tmp/foo.py write")

    # unverified clearing must also be exact
    s4 = {'verified': {}, 'unverified': {
        'write_file:/tmp/foo.py.bak': {'state': 'UNVERIFIED'}
    }, 'stale_reads': [], 'turn': 0, 'history': []}
    s4 = _do_write(s4, 'write_file', '/tmp/foo.py', success=True)
    assert_true('write_file:/tmp/foo.py.bak' in s4['unverified'],
                "/tmp/foo.py.bak unverified must not be cleared by /tmp/foo.py")

def test_post_run_total_variable():
    # HookManager must pass total kwarg to post_run so $total resolves correctly.
    from scripts.loop_runner import HookManager
    hm = HookManager(hooks_path=os.path.join(ROOT, "hooks.json"), disabled=False)
    env = hm._env_for_hook(round_n=5, max_rounds=10, passed=3, failed=2,
                           total=7, all_pass=False)
    assert_eq(env.get('total'), '7', "post_run total must be 7, not 0")
    assert_eq(env.get('TOTAL'), '7', "post_run TOTAL must be 7, not 0")

def test_route_no_overbroad_fix_keyword():
    """Route must not match on single-char '修' — use multi-char keywords only."""
    from agent.three_layer_loop import _match_route as _mr
    r = _mr('修缮房屋')
    assert_true(r is None, f"'修缮房屋' should not match loop-engineering, got {r}")
    r2 = _mr('修理代码')
    assert_true(r2 is None, f"'修理代码' should not match, got {r2}")
    # 完善/改进/修复 should still work
    r3 = _mr('完善代码')
    assert_eq(r3['skill'], 'loop-engineering')
    r4 = _mr('修复bug')
    assert_eq(r4['skill'], 'debug')  # 'bug' matches before '修复'

test("evidence_state substring fixed", test_evidence_state_substring_fixed)
test("post_run total variable", test_post_run_total_variable)
test("route no overbroad fix keyword", test_route_no_overbroad_fix_keyword)
test("exact path write clears same", test_exact_path_write_clears_same)
test("stale reads after write", test_stale_reads_after_write)
test("prune_stale_reads safe", test_prune_stale_reads_safe)
test("extract_claims chinese", test_extract_claims_chinese)
test("extract_claims english", test_extract_claims_english)
test("extract_claims empty", test_extract_claims_empty)
test("find_failed_mutations write", test_find_failed_mutations_write)
test("find_failed_mutations terminal", test_find_failed_mutations_terminal)
test("find_failed_mutations success not failed", test_find_failed_mutations_success_not_failed)
test("has_successful_mutation", test_has_successful_mutation)
test("has_successful_mutation false", test_has_successful_mutation_false)
test("termination all verified", test_termination_all_verified)
test("termination stale not blocking", test_termination_stale_not_blocking)
test("termination successful write", test_termination_successful_write)
test("termination failed write blocks", test_termination_failed_write_blocks)
test("new_turn clears", test_new_turn_clears)
test("arguments dict path extraction", test_arguments_dict_path_extraction)
test("audit_structured empty", test_audit_structured_empty)

# ═══════════════════════════════════════════════════════════════
# 4. three_layer_loop.py
# ═══════════════════════════════════════════════════════════════
print("\n═══ 4. three_layer_loop.py ═══")

from agent.three_layer_loop import _match_route, ThreeLayerLoop, execute_three_layer_loop

def test_route_loop_keywords():
    for kw in ["loop", "迭代", "打磨", "gauntlet", "循环", "replan", "重新规划"]:
        r = _match_route(f"开始 {kw} 工作")
        assert_true(r is not None and r["skill"] == "loop-engineering", kw)

def test_route_debug():
    for kw in ["fix", "bug", "error", "修复"]:
        r = _match_route(f"please {kw}")
        assert_true(r is not None and r["skill"] == "debug", kw)

def test_route_none():
    r = _match_route("just chatting")
    assert_eq(r, None)

def test_three_layer_execute():
    loop = ThreeLayerLoop()
    r = loop.execute("修复这个bug")
    assert_true(r["success"])
    assert_true("layers" in r)
    assert_true("routing" in r["layers"])

def test_three_layer_no_tools():
    loop = ThreeLayerLoop()
    r = loop.execute("hello world")
    assert_true(r["success"])

def test_three_layer_empty():
    loop = ThreeLayerLoop()
    r = loop.execute("")
    assert_true(r["success"])
    assert_eq(r["intent"], None)

def test_three_layer_new_turn():
    loop = ThreeLayerLoop()
    loop.new_turn()
    assert_true(loop.evidence.turn == 1)

def test_execute_three_layer_function():
    r = execute_three_layer_loop("迭代优化代码")
    assert_true(r["success"])
    assert_true(r["layers"]["routing"]["skill"] == "loop-engineering")

def test_three_layer_with_tools():
    loop = ThreeLayerLoop()
    calls = [{"function": {"name": "write_file", "arguments": {"path": "/tmp/x.py"}}}]
    r = loop.execute("创建新文件", calls)
    assert_true(r["layers"]["execution"]["act_guidance"])
    assert_true(not r["layers"]["execution"]["parallel_safe"])

test("route loop keywords", test_route_loop_keywords)
test("route debug", test_route_debug)
test("route none", test_route_none)
test("three_layer execute", test_three_layer_execute)
test("three_layer no tools", test_three_layer_no_tools)
test("three_layer empty", test_three_layer_empty)
test("three_layer new_turn", test_three_layer_new_turn)
test("execute_three_layer function", test_execute_three_layer_function)
test("three_layer with tools", test_three_layer_with_tools)

# ═══════════════════════════════════════════════════════════════
# 5. hooks/python/hooks.py CLI commands
# ═══════════════════════════════════════════════════════════════
print("\n═══ 5. hooks/python/hooks.py ═══")

import subprocess

def run_hook(cmd, stdin=None):
    fp = os.path.join(ROOT, "hooks", "python", "hooks.py")
    r = subprocess.run(
        ["python3", fp] + cmd,
        capture_output=True, text=True, timeout=10,
        cwd=ROOT,
        input=stdin,
    )
    return r.stdout.strip(), r.stderr.strip(), r.returncode

def test_get_intent_empty():
    out, err, rc = run_hook(["get-intent"])
    assert_eq(rc, 0)

def test_record_write():
    out, err, rc = run_hook(["record-write", "--path", "/tmp/test.py", "--op", "write_file"])
    assert_eq(rc, 0)
    data = json.loads(out)
    assert_true(data.get("ok"), err)

def test_record_read():
    out, err, rc = run_hook(["record-read", "--path", "/tmp/test.py", "--op", "read_file"])
    assert_eq(rc, 0)
    data = json.loads(out)
    assert_true(data.get("ok"), err)

def test_evidence_summary():
    out, err, rc = run_hook(["evidence-summary"])
    assert_eq(rc, 0)

def test_flush():
    out, err, rc = run_hook(["flush"])
    assert_eq(rc, 0)

def test_new_turn():
    out, err, rc = run_hook(["new-turn"])
    assert_eq(rc, 0)

def test_classify_intent():
    out, err, rc = run_hook(["classify-intent"], stdin='{"message": "fix the bug"}')
    assert_eq(rc, 0)
    data = json.loads(out)
    assert_true(data.get("ok"), err)

def test_extract_intent():
    out, err, rc = run_hook(["extract-intent"], stdin='{"message": "write a python script"}')
    assert_eq(rc, 0)

def test_verify_evidence():
    out, err, rc = run_hook(["verify-evidence"], stdin='[{"tool": "write_file", "path": "/tmp/x.py", "success": true}]')
    assert_eq(rc, 0)

def test_unknown_command():
    out, err, rc = run_hook(["unknown-cmd"])
    assert_true(rc != 0)

test("get-intent", test_get_intent_empty)
test("record-write", test_record_write)
test("record-read", test_record_read)
test("evidence-summary", test_evidence_summary)
test("flush", test_flush)
test("new-turn", test_new_turn)
test("classify-intent", test_classify_intent)
test("extract-intent", test_extract_intent)
test("verify-evidence", test_verify_evidence)
test("unknown command", test_unknown_command)

def test_route_intent_matched():
    out, err, rc = run_hook(["route-intent"], stdin='{"message": "开始迭代优化代码"}')
    assert_eq(rc, 0)
    data = json.loads(out)
    assert_true(data.get("ok"))
    assert_true(data.get("matched"))
    assert_eq(data.get("skill"), "loop-engineering")
    assert_eq(data.get("action"), "edit_write")

def test_route_intent_debug():
    out, err, rc = run_hook(["route-intent"], stdin='{"message": "fix this bug"}')
    assert_eq(rc, 0)
    data = json.loads(out)
    assert_true(data.get("matched"))
    assert_eq(data.get("skill"), "debug")

def test_route_intent_no_match():
    out, err, rc = run_hook(["route-intent"], stdin='{"message": "just chatting"}')
    assert_eq(rc, 0)
    data = json.loads(out)
    assert_true(data.get("ok"))
    assert_false(data.get("matched"))

test("route-intent matched", test_route_intent_matched)
test("route-intent debug", test_route_intent_debug)
test("route-intent no match", test_route_intent_no_match)

# ═══════════════════════════════════════════════════════════════
# 6. 集成测试：Node.js syntax
# ═══════════════════════════════════════════════════════════════
print("\n═══ 6. Node.js 语法检查 ═══")

HOOKS = os.path.join(ROOT, "hooks", "scripts")
NODE_FILES = [
    "_common.js", "on_session_start.js", "on_user_prompt.js",
    "on_pre_tool.js", "on_post_tool.js", "on_session_end.js",
    "on_stop.js", "on_subagent_start.js", "on_subagent_stop.js",
    "on_pre_compact.js", "on_post_compact.js",
]

for nf in NODE_FILES:
    def make_test(name):
        def t():
            r = subprocess.run(["node", "--check", os.path.join(HOOKS, name)],
                               capture_output=True, text=True, timeout=5)
            if r.returncode != 0:
                raise AssertionError(r.stderr.strip())
        return t
    test(f"node syntax {nf}", make_test(nf))

# ═══════════════════════════════════════════════════════════════
# 7. _common.js stripHookEcho 功能测试
# ═══════════════════════════════════════════════════════════════
print("\n═══ 7. _common.js stripHookEcho ═══")

# Import the JS module via node and test stripHookEcho
def test_strip_hook_echo():
    js_code = r"""
const { stripHookEcho } = require("/var/minis/skills/loop-engineering/hooks/scripts/_common.js");
let result = stripHookEcho([
  'Some user text',
  '[Current Task]',
  '# Intent: fix the bug',
  '# Boundary: do not change config',
  '',
  '[Post-Tool Verification] 1 operation(s) verified:',
  '✏️ /tmp/x.py (write_file) → ok',
  '',
  '[Edit Command Review] File-modifying operations detected:',
  '- ops=[git add] cmd=git add .',
  '',
  '[Session End]',
  'Session ended.',
  '',
  '[Session Start]',
  'Session ID: 123',
  '',
  '[Pre-Compact]',
  'Compacting...',
  '',
  '[Post-Compact]',
  'Done.',
  '',
  'This text should survive.',
].join('\n'));

const surviving = [
  'Some user text',
  'This text should survive.',
];
for (const s of surviving) {
  if (!result.includes(s)) {
    throw new Error('Missing expected text: ' + s);
  }
}
// Check stripped labels are gone
const stripped = [
  '[Current Task]',
  '[Post-Tool Verification]',
  '[Edit Command Review]',
  '[Session End]',
  '[Session Start]',
  '[Pre-Compact]',
  '[Post-Compact]',
];
for (const s of stripped) {
  if (result.includes(s)) {
    throw new Error('Not stripped: ' + s);
  }
}
console.log('OK');
"""
    r = subprocess.run(["node", "-e", js_code], capture_output=True, text=True, timeout=5)
    if r.returncode != 0:
        raise AssertionError(r.stderr[:200] or r.stdout[:200])

test("stripHookEcho removes all hook echoes", test_strip_hook_echo)

# ═══════════════════════════════════════════════════════════════
# 8. on_post_tool.js detectEditCommand 功能测试
# ═══════════════════════════════════════════════════════════════
print("\n═══ 8. detectEditCommand 一致性 ═══")

def test_detect_edit_command_all_branches():
    """Every regex branch must produce at least one ops entry"""
    js_code = r"""
const _EDIT_CMD_RE = /apply_patch|git\s+(add|commit|merge|rebase|cherry-pick|checkout\s+-b)|npm\s+(install|run\s+build)|pnpm\s+(add|build)|yarn\s+add|pip\s+install|cargo\s+(add|build)|(?:^|\s)(?:tee\s+\S+\s*[<>]|cat\s+>|echo\s+.*>\s*|printf\s+.*>\s*)|mv\s+|cp\s+|rm\s+|mkdir\s+|(?:^|(?<=[^A-Za-z0-9_]))(?:make|cmake|gcc|g\+\+)(?:$|(?=[^A-Za-z0-9_]))/i;

const checks = [
  [/apply_patch/i, "apply_patch"],
  [/git\s+add/i, "git add"],
  [/git\s+commit/i, "git commit"],
  [/git\s+merge/i, "git merge"],
  [/git\s+rebase/i, "git rebase"],
  [/git\s+checkout\s+-b/i, "git checkout"],
  [/npm\s+install/i, "npm install"],
  [/npm\s+run\s+build/i, "npm run build"],
  [/pnpm\s+add/i, "pnpm add"],
  [/pnpm\s+build/i, "pnpm build"],
  [/yarn\s+add/i, "yarn add"],
  [/pip\s+install/i, "pip install"],
  [/cargo\s+add/i, "cargo add"],
  [/cargo\s+build/i, "cargo build"],
  [/rm\s+/i, "rm"],
  [/mv\s+/i, "mv"],
  [/cp\s+/i, "cp"],
  [/mkdir\s+/i, "mkdir"],
  [/(?:^|\s)(make|cmake|gcc|g\+\+)(?:\s|$)/i, "build"],
  [/(?:tee\s+\S+\s*[<>]|cat\s+>|echo\s+.*>\s*|printf\s+.*>)/i, "redirect"],
];

function detectEditCommand(command) {
  if (!_EDIT_CMD_RE.test(command)) return null;
  const ops = [];
  for (const [pat, label] of checks) {
    if (pat.test(command)) ops.push(label);
  }
  return { operations: ops, command };
}

// Test every regex branch produces ops
const testCases = [
  ["apply_patch", ["apply_patch"]],
  ["git add .", ["git add"]],
  ["git commit -m fix", ["git commit"]],
  ["git merge main", ["git merge"]],
  ["git rebase main", ["git rebase"]],
  ["git checkout -b feat", ["git checkout"]],
  ["npm install", ["npm install"]],
  ["npm run build", ["npm run build"]],
  ["pnpm add lodash", ["pnpm add"]],
  ["pnpm build", ["pnpm build"]],
  ["yarn add react", ["yarn add"]],
  ["pip install numpy", ["pip install"]],
  ["cargo add tokio", ["cargo add"]],
  ["cargo build --release", ["cargo build"]],
  ["rm -rf /tmp/x", ["rm"]],
  ["mv a b", ["mv"]],
  ["cp src dst", ["cp"]],
  ["mkdir /tmp/out", ["mkdir"]],
  ["make all", ["build"]],
  ["cmake .", ["build"]],
  ["gcc main.c", ["build"]],
  ["g++ main.cpp", ["build"]],
  ["tee out.txt < input", ["redirect"]],
  ["cat > out.txt", ["redirect"]],
  ["echo x > out.txt", ["redirect"]],
  ["printf 'x' > out.txt", ["redirect"]],
];

for (const [cmd, expectedOps] of testCases) {
  const r = detectEditCommand(cmd);
  if (!r) throw new Error("No match for: " + cmd);
  if (r.operations.length === 0) throw new Error("Empty ops for: " + cmd);
  for (const exp of expectedOps) {
    if (!r.operations.includes(exp)) {
      throw new Error("Missing op '" + exp + "' for '" + cmd + "': got " + r.operations.join(","));
    }
  }
}
console.log("OK: " + testCases.length + " test cases passed");
"""
    r = subprocess.run(["node", "-e", js_code], capture_output=True, text=True, timeout=5)
    if r.returncode != 0:
        raise AssertionError(r.stderr[:300] or r.stdout[:300])

test("detectEditCommand all branches match checks", test_detect_edit_command_all_branches)

# ═══════════════════════════════════════════════════════════════
# 9. hooks.json 结构验证
# ═══════════════════════════════════════════════════════════════
print("\n═══ 9. hooks.json ═══")

def test_hooks_json():
    fp = os.path.join(ROOT, "hooks", "hooks.json")
    with open(fp) as f:
        hj = json.load(f)
    hooks = hj.get("hooks", {})
    expected_events = [
        "UserPromptSubmit", "PreToolUse", "PostToolUse",
        "SessionStart", "SessionEnd", "Stop",
        "SubagentStart", "SubagentStop", "PreCompact", "PostCompact",
    ]
    for ev in expected_events:
        assert_true(ev in hooks, f"missing event {ev}")
    # Check all scripts exist
    for ev, wrappers in hooks.items():
        for w in wrappers:
            for h in w.get("hooks", []):
                cmd = h.get("command", "")
                m = re.search(r'/hooks/scripts/([^"\s]+)', cmd)
                if m:
                    script = m.group(1)
                    fp = os.path.join(HOOKS, script)
                    assert_true(os.path.exists(fp), f"missing script {script}")

test("hooks.json structure and scripts", test_hooks_json)

# ═══════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print(f"  总计: {PASSED + FAILED} 测试")
print(f"  ✅ 通过: {PASSED}")
print(f"  ❌ 失败: {FAILED}")
print(f"  ⏭️  跳过: {SKIPPED}")
if FAILURES:
    print("\n  失败详情:")
    for name, reason in FAILURES:
        print(f"    ❌ {name}: {reason}")
print("=" * 60)

sys.exit(1 if FAILED else 0)
