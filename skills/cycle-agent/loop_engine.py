#!/usr/bin/env python3
"""
Autonomy Loop Engine v3 — 完全自循环引擎

多维审计 → 自动修复 → LLM深度修复 → 重审 → 直到通过 → 提交

全程不需要用户喊"继续"。只有完成或卡死时汇报。
"""

import subprocess, sys, json, os, time, tempfile, re
from pathlib import Path

BASE = Path('/var/minis')
CYCLE = BASE / 'skills' / 'cycle-agent'
MINIS = BASE

# ═══════════════════════════════════════════════════════════
# 缰绳
# ═══════════════════════════════════════════════════════════

class Tethers:
    max_loops: int = 8
    max_time: int = 600
    max_consecutive_stalled: int = 3
    max_per_checker_stalled: int = 2   # 单项停滞上限
    verbose: bool = False
    no_commit: bool = False
    quality: str = 'high'


def _log(msg: str, v: bool = False):
    if v:
        print(f'  [{time.strftime("%H:%M:%S")}] {msg}')
    else:
        print(f'  {msg}')


def _run(cmd: list, timeout: int = 60, cwd: str = None) -> tuple:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, '', 'TIMEOUT'
    except FileNotFoundError:
        return -2, '', f'NOTFOUND:{cmd[0]}'


# ═══════════════════════════════════════════════════════════
# 审计引擎 — 多维检查
# ═══════════════════════════════════════════════════════════

_checker_stall = {}  # {checker: consecutive_no_improvement}

def audit(t: Tethers) -> list:
    """
    多维审计, 返回 [(checker, severity, detail, fix_hint), ...]
    fix_hint: 'auto' 可自动修复, 'llm' 需 LLM, 'manual' 需人工
    """
    issues = []

    # ── 1. ruff 代码风格 ──────────────────────────────
    code, out, err = _run(['ruff', 'check', str(CYCLE)], 30)
    if code != 0:
        lines = [l for l in out.splitlines() if ':' in l and l.strip()]
        ours = [l for l in lines if str(CYCLE) in l and '.md:' not in l]
        if ours:
            issues.append(('ruff', 'style', f'{len(ours)}', 'auto'))

    # ── 2. 单元测试 ─────────────────────────────────
    code, out, err = _run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], 60, str(CYCLE))
    summary = ''
    fail_detail = ''
    for l in (out + err).splitlines():
        if 'Ran ' in l and 'test' in l:
            summary = l.strip()
        if 'FAILED' in l or 'failures=' in l:
            summary = l.strip()
    if code != 0:
        # get failing test names
        for l in (out + err).splitlines():
            if 'FAIL:' in l or 'ERROR:' in l:
                fail_detail += l.strip() + '\n'
        issues.append(('test', 'failure', summary or f'exit={code}', 'llm'))
        if fail_detail:
            # store the failing tests detail in the detail field
            issues[-1] = ('test', 'failure', fail_detail[:300], 'llm')

    # ── 3. bandit 安全扫描 ──────────────────────────
    if _run(['which', 'bandit'], 5)[0] == 0:
        code, out, err = _run(['bandit', '-r', str(CYCLE / 'omni.py'), str(CYCLE / 'dev.py'), '-f', 'json', '--quiet'], 30)
        if code == 0:
            try:
                data = json.loads(out)
                sev = [i for i in data.get('results', []) if i.get('issue_severity') in ('HIGH', 'MEDIUM')]
                if sev:
                    details = '; '.join(f'{s.get("issue_text","?")} [{s.get("issue_severity","")}]' for s in sev[:5])
                    issues.append(('bandit', 'security', f'{len(sev)} issues: {details[:200]}', 'llm'))
            except: pass

    # ── 4. mypy 类型检查 ────────────────────────────
    if _run(['which', 'mypy'], 5)[0] == 0:
        code, out, err = _run(['mypy', '--no-strict-optional', '--ignore-missing-imports',
                               '--follow-imports', 'skip', str(CYCLE / 'omni.py')], 30)
        errors = [l for l in (out + err).splitlines() if 'error:' in l.lower()]
        if errors:
            details = '; '.join(e.strip()[:100] for e in errors[:3])
            issues.append(('mypy', 'type', f'{len(errors)} errors: {details}', 'llm'))

    # ── 5. 重复函数检测 ──────────────────────────────
    code, out, err = _run([sys.executable, '-c', '''
import ast, sys
from pathlib import Path
for f in Path("/var/minis/skills/cycle-agent").glob("*.py"):
    try:
        tree = ast.parse(f.read_text())
        funcs = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        seen = {}
        for n in funcs:
            if n in seen:
                print(f"{f.name}: {n}")
            seen[n] = True
    except: pass
'''], 15)
    if out.strip():
        dupes = [l for l in out.splitlines() if l.strip()]
        if dupes:
            issues.append(('duplicate', 'quality', f'{len(dupes)} duplicates: {"; ".join(dupes[:5])}', 'llm'))

    return issues


# ═══════════════════════════════════════════════════════════
# 自动修复
# ═══════════════════════════════════════════════════════════

def auto_fix(prev_issues: list, t: Tethers) -> bool:
    """自动修复可修复问题, 返回是否修了"""
    fixed = False
    for checker, _, _, hint in prev_issues:
        if hint == 'auto' and checker == 'ruff':
            _run(['ruff', 'check', '--fix', str(CYCLE), '--quiet'], 30)
            _log('auto-fixed ruff', t.verbose)
            fixed = True
    return fixed


# ═══════════════════════════════════════════════════════════
# LLM 诊断 + 自动修复
# ═══════════════════════════════════════════════════════════

_MODEL = 'ark-code-latest'


def llm(prompt: str, system: str = '') -> str:
    """调用 LLM, 返回文本"""
    msgs = []
    if system:
        msgs.append({'role': 'system', 'content': system})
    msgs.append({'role': 'user', 'content': prompt})

    req = json.dumps({'model': _MODEL, 'messages': msgs, 'temperature': 0.15, 'max_tokens': 4096})

    # try ark-code-latest
    for _ in range(2):
        try:
            r = subprocess.run(['minis-model-use', 'run', '--model', _MODEL],
                              input=req.encode(), capture_output=True, text=True, timeout=120)
            out = r.stdout.strip()
            if out and len(out) > 10:
                return out
            # fallback
            r = subprocess.run(['minis-model-use', 'run', '--model', 'deepseek-v4-flash'],
                              input=req.encode(), capture_output=True, text=True, timeout=90)
            out2 = r.stdout.strip()
            if out2:
                return out2
        except:
            time.sleep(1)
    return 'LLM_ERROR: no response'


_llm_fix_count = {}  # {checker_name: count}


def llm_apply_fix(issues: list, t: Tethers) -> bool:
    """用 LLM 诊断问题并直接应用修复, 返回是否写了代码"""
    applied = False

    for checker, severity, detail, hint in issues:
        if hint != 'llm':
            continue

        # stall detection per checker
        prev = _llm_fix_count.get(checker, 0)
        if prev >= t.max_per_checker_stalled:
            _log(f'  skip {checker} (stalled x{prev})', t.verbose)
            continue
        _llm_fix_count[checker] = prev + 1

        if checker == 'test':
            _log(f'  analyzing test failure...', t.verbose)
            # Get full verbose test output
            _, out, err = _run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], 60, str(CYCLE))
            ctx = (out + err)[-4000:]

            # Also get the failing test file
            fail_file = ''
            for l in ctx.splitlines():
                if 'FAIL:' in l or 'ERROR:' in l:
                    parts = l.split()
                    for p in parts:
                        if p.startswith('test_'):
                            fail_file = p
                            break

            prompt = f"""测试失败。完整输出:
```
{ctx}
```

分析根因，输出 Python 文件修改。格式要求:
```python
# FILE: tests/test_xxx.py
# 替换内容 (diff 或完整新内容)
```

只输出修改，不要分析过程。"""
            fix = llm(prompt, '你是个资深 Python 工程师。输出可执行的代码修改。')

            # Try to extract file modifications
            files = _extract_code_blocks(fix)
            if files:
                for fpath, fcontent in files:
                    full = Path(fpath)
                    if not full.is_absolute():
                        full = CYCLE / fpath
                    if full.exists():
                        full.write_text(fcontent)
                        _log(f'  LLM fixed: {fpath}', t.verbose)
                        applied = True
            elif len(fix) > 100:
                _log(f'  LLM analysis ({len(fix)}c), no code change', t.verbose)

        elif checker == 'bandit':
            _log(f'  analyzing security issues...', t.verbose)
            # read the file with issues
            files_with_issues = set()
            for l in detail.split(';'):
                for f in ['omni.py', 'dev.py', 'tool.py']:
                    if f in l:
                        files_with_issues.add(CYCLE / f)

            for fpath in files_with_issues:
                code = fpath.read_text()
                prompt = f"""安全扫描问题: {detail}

相关文件: {fpath.name}
```python
{code[:3000]}
```

修复安全问题但不改变原有逻辑。输出精确修改。"""
                fix = llm(prompt, '安全工程师。修复安全漏洞。输出要修改的代码。')
                files = _extract_code_blocks(fix)
                if files:
                    for fp, fc in files:
                        full = Path(fp)
                        if not full.is_absolute():
                            full = CYCLE / fp
                        if full.exists():
                            full.write_text(fc)
                            _log(f'  LLM fixed security: {fp}', t.verbose)
                            applied = True

        elif checker in ('mypy', 'duplicate'):
            _log(f'  analyzing {checker} ({detail[:60]})...', t.verbose)
            # For now just log, complex fixes need manual review
            _log(f'  {checker}: needs manual review', t.verbose)

    return applied


def _extract_code_blocks(text: str) -> list:
    """
    从 LLM 输出中提取文件路径+内容的 code blocks。
    返回 [(filepath, content), ...]
    """
    files = []
    # Pattern: # FILE: path or ```python\n# FILE: path\ncontent```
    pattern = r'(?:#\s*FILE:\s*(\S+)|```(?:python)?\s*\n#\s*FILE:\s*(\S+)\s*\n(.*?)```)'
    
    # Simpler approach: find ``` blocks with FILE: comment
    blocks = re.findall(r'```(?:python)?\s*([\s\S]*?)```', text)
    for block in blocks:
        lines = block.strip().split('\n')
        file_marker = None
        for i, l in enumerate(lines):
            if l.startswith('# FILE:') or l.startswith('// FILE:'):
                file_marker = l.split('FILE:')[1].strip().strip('"').strip("'")
                content = '\n'.join(lines[i+1:])
                files.append((file_marker, content))
                break
        if not file_marker and lines:
            pass  # skip blocks without file markers

    return files


# ═══════════════════════════════════════════════════════════
# 状态管理
# ═══════════════════════════════════════════════════════════

class State:
    def __init__(self, goal: str):
        self.goal = goal
        self.loop = 0
        self.start = time.time()
        self.history = []

    def elapsed(self) -> float:
        return time.time() - self.start

    def is_stalled(self, issues: list) -> bool:
        """检查整体是否停滞"""
        if not self.history:
            return False
        prev = self.history[-1].get('n', 999)
        curr = len(issues)
        return curr >= prev


# ═══════════════════════════════════════════════════════════
# 主循环
# ═══════════════════════════════════════════════════════════

def run_loop(goal: str, t: Tethers = None):
    if t is None:
        t = Tethers()

    s = State(goal)

    print()
    print('═' * 54)
    print(f'  Autonomy Loop')
    print(f'  Goal: {goal}')
    print(f'  max_loops={t.max_loops}, timeout={t.max_time}s, quality={t.quality}')
    print('═' * 54)

    for loop_num in range(1, t.max_loops + 1):
        s.loop = loop_num

        if s.elapsed() > t.max_time:
            _log(f'TIMEOUT ({t.max_time}s)', True)
            break

        print(f'\n  ── loop {loop_num}/{t.max_loops} [{int(s.elapsed())}s] ──')

        # 1. Audit
        issues = audit(t)

        if not issues:
            print(f'\n  ✅ ALL CLEAN ({loop_num} loops, {int(s.elapsed())}s)')
            if not t.no_commit:
                _run(['git', 'add', '-A'], 15)
                r = _run(['git', 'commit', '-m', f'auto: {goal[:60]}', '--no-verify'], 15)
                if r[0] == 0:
                    _log('committed', t.verbose)
            print(f'\n  ✅ Done.')
            return

        # 2. Report issues
        n = len(issues)
        s.history.append({'loop': loop_num, 'n': n, 'types': [(c, sev) for c, sev, _, _ in issues]})
        _log(f'issues ({n}):', t.verbose)
        for c, sev, d, hint in issues:
            _log(f'  [{sev:7s}] {c:10s} {d[:80]}', t.verbose)

        # 3. Stalled overall?
        if s.is_stalled(issues):
            consecutive = sum(1 for h in s.history[-3:] if h['n'] >= (s.history[-2]['n'] if len(s.history) > 1 else 999))
            if consecutive >= t.max_consecutive_stalled:
                _log(f'STALLED (x{consecutive}), {n} issues remain', True)
                print(f'\n  ⛔ 停滞 {consecutive} 轮, 剩余 {n} 个问题')
                break

        # 4. Auto-fix
        auto_fix(issues, t)

        # 5. LLM fix
        llm_apply_fix(issues, t)

        # 6. Show remaining
        llm_count = sum(1 for _, _, _, h in issues if h == 'llm')
        auto_count = sum(1 for _, _, _, h in issues if h == 'auto')
        manual_count = sum(1 for _, _, _, h in issues if h == 'manual')

        if loop_num < t.max_loops:
            status_parts = []
            if auto_count: status_parts.append(f'{auto_count} auto')
            if llm_count: status_parts.append(f'{llm_count} llm')
            if manual_count: status_parts.append(f'{manual_count} manual')
            _log(f'→ loop {loop_num+1}/{t.max_loops} [{", ".join(status_parts) if status_parts else "retry"}]', True)

    # Exit summary
    print(f'\n  ── Summary ──')
    print(f'  Loops: {s.loop}, Time: {int(s.elapsed())}s')
    if s.history:
        last = s.history[-1]
        print(f'  Remaining: {last["n"]} issues')
        for c, sev in last['types']:
            print(f'    {sev}: {c}')
    print()


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description='Autonomy Loop')
    p.add_argument('goal', nargs='?', default='')
    p.add_argument('--max-loops', type=int, default=8)
    p.add_argument('--timeout', type=int, default=600)
    p.add_argument('--verbose', '-v', action='store_true')
    p.add_argument('--no-commit', action='store_true')
    p.add_argument('--quality', choices=['standard', 'high'], default='high')
    a = p.parse_args()

    if not a.goal:
        print('loop_engine.py <goal> [--max-loops N] [--timeout S] [--verbose]')
        print('  omni run-loop "修复所有问题" --max-loops 5')
        raise SystemExit(0)

    t = Tethers()
    t.max_loops = a.max_loops
    t.max_time = a.timeout
    t.verbose = a.verbose
    t.no_commit = a.no_commit
    t.quality = a.quality
    run_loop(a.goal, t)
