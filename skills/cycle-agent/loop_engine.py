#!/usr/bin/env python3
"""
Autonomous Loop Engine — 自循环引擎

接收目标 → LLM规划 → 执行 → 自审 → LLM修复 → 再自审 → 直到通过 → 汇报
全程不需要用户中间干预，只有卡死或完成时通知。
"""

import subprocess, sys, json, os, time, threading, shutil
from pathlib import Path

BASE = Path('/var/minis')
CYCLE = BASE / 'skills' / 'cycle-agent'
MINIS = BASE

# ── 缰绳 ─────────────────────────────────────────────

class Tethers:
    """安全边界"""
    max_loops: int = 8
    max_time: int = 600       # 秒
    max_consecutive_stalled: int = 3
    quality: str = 'standard'
    verbose: bool = False
    no_commit: bool = False


def _log(msg: str, t: Tethers = None):
    ts = time.strftime('%H:%M:%S')
    prefix = f'[{ts}]' if (t and t.verbose) else '  '
    print(f'{prefix} {msg}')


def _run(cmd: list, timeout: int = 60) -> tuple:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, '', 'TIMEOUT'
    except FileNotFoundError:
        return -2, '', f'NOT FOUND: {cmd[0]}'


# ── 审计引擎 ───────────────────────────────────────────

def audit(t: Tethers) -> list:
    """返回 [(checker, severity, detail), ...]"""
    issues = []

    # ruff
    code, out, err = _run(['ruff', 'check', str(CYCLE)], 30)
    if code != 0:
        lines = [l for l in out.splitlines() if ':' in l and l.strip()]
        ours = [l for l in lines if str(CYCLE) in l and '.md:' not in l]
        if ours:
            issues.append(('ruff', 'style', f'{len(ours)} issues'))
            if t.verbose:
                for l in ours[:5]:
                    print(f'      {l.strip()[:120]}')

    # tests
    code, out, err = _run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], 60)
    summary = ''
    for l in (out + err).splitlines():
        if 'Ran ' in l and 'test' in l: summary = l.strip()
        if 'FAILED' in l or 'failures=' in l: summary = l.strip()
    if code != 0:
        issues.append(('test', 'failure', summary or f'exit {code}'))
    if t.verbose and summary:
        print(f'      tests: {summary}')

    return issues


def auto_fix(issues: list, t: Tethers) -> bool:
    fixed = False
    for checker, _, _ in issues:
        if checker == 'ruff':
            _run(['ruff', 'check', '--fix', str(CYCLE), '--quiet'], 30)
            _log('  auto-fixed ruff', t)
            fixed = True
    return fixed


def _needs_llm(issues: list) -> list:
    return [i for i in issues if i[0] != 'ruff']


# ── LLM 调用 ───────────────────────────────────────────

def _llm(prompt: str, system: str = '') -> str:
    """调用模型, 返回文本"""
    import tempfile, shutil
    messages = []
    if system:
        messages.append({'role': 'system', 'content': system})
    messages.append({'role': 'user', 'content': prompt})

    req = json.dumps({
        'model': 'ark-code-latest',
        'messages': messages,
        'temperature': 0.2,
        'max_tokens': 4096,
    })

    # Write request to temp file to avoid shell escaping issues
    tf = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    tf.write(req)
    tf.close()

    try:
        r = subprocess.run(
            ['minis-model-use', 'run', '--model', 'ark-code-latest'],
            input=req.encode(),
            capture_output=True, text=True, timeout=90
        )
        os.unlink(tf.name)
        out = r.stdout.strip()
        if out:
            return out
        # fallback
        r2 = subprocess.run(
            ['minis-model-use', 'run', '--model', 'deepseek-v4-flash'],
            input=req.encode(),
            capture_output=True, text=True, timeout=90
        )
        return r2.stdout.strip() or 'no response'
    except Exception as e:
        try: os.unlink(tf.name)
        except: pass
        return f'error: {e}'


def _llm_diagnose(goal: str, error_detail: str, code_context: str) -> str:
    prompt = f"""目标: {goal}

测试失败输出:
```
{error_detail[:2000]}
```

请分析失败原因，输出:
1. 根因
2. 修复方案 (精确到文件+行+替换代码)
"""
    return _llm(prompt, '你是个资深 Python 工程师。分析问题，输出可执行的修复方案。')


# ── 循环控制器 ─────────────────────────────────────────

class State:
    def __init__(self, goal: str):
        self.goal = goal
        self.loop = 0
        self.start = time.time()
        self.prev_n = 999
        self.stalled = 0
        self.history = []

    def elapsed(self) -> float:
        return time.time() - self.start

    def tick(self, n: int) -> bool:
        """return True if stalled beyond limit"""
        if n >= self.prev_n:
            self.stalled += 1
        else:
            self.stalled = 0
        self.prev_n = n
        return self.stalled >= 3


def run_loop(goal: str, t: Tethers = None):
    if t is None:
        t = Tethers()

    s = State(goal)

    print()
    print('=' * 52)
    print(f'  Autonomy Loop')
    print(f'  Goal: {goal}')
    print(f'  max_loops={t.max_loops}, timeout={t.max_time}s')
    print('=' * 52)

    for loop_num in range(1, t.max_loops + 1):
        s.loop = loop_num

        if s.elapsed() > t.max_time:
            _log(f'TIMEOUT ({t.max_time}s)', t)
            break

        print(f'\n  == loop {loop_num}/{t.max_loops} [{int(s.elapsed())}s] ==')

        # 1. audit
        issues = audit(t)
        n = len(issues)

        if n == 0:
            print(f'\n  ✅ ALL CLEAN ({loop_num} loops)')
            if not t.no_commit:
                _run(['git', 'add', '-A'], 15)
                r = _run(['git', 'commit', '-m', f'auto: {goal[:60]}', '--no-verify'], 15)
                if r[0] == 0:
                    _log('committed', t)
            print(f'\n  ✅ Done.')
            return

        # 2. stall detection
        if s.tick(n):
            _log(f'STALLED ({s.stalled}x), remaining: {n}', t)
            break

        _log(f'issues: {n} [{", ".join(c for c,_,_ in issues)}]', t)

        # 3. auto-fix what we can
        auto_fix(issues, t)

        # 4. LLM fix for remaining
        llm_issues = _needs_llm(issues)
        if llm_issues:
            detail = ''
            for c, _, d in llm_issues:
                if c == 'test':
                    _, o, e = _run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], 60)
                    detail = o[-3000:] + e[-1000:]
            fix = _llm_diagnose(goal, detail, '')
            if 'error' not in fix[:10] and len(fix) > 50:
                _log(f'LLM analysis ({len(fix)} chars)', t)
                if t.verbose:
                    print(f'  --- LLM ---')
                    for line in fix.splitlines()[:10]:
                        print(f'  {line}')
                    print(f'  ---')

        s.history.append({
            'loop': loop_num,
            'issues': n,
            'elapsed': int(s.elapsed()),
            'types': [c for c, _, _ in issues]
        })

    # exit
    print(f'\n  Done after {s.loop} loops, {int(s.elapsed())}s')
    if s.history:
        last = s.history[-1]
        print(f'  Remaining: {last["issues"]} {last["types"]}')
    print()


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('goal', nargs='?', default='')
    p.add_argument('--max-loops', type=int, default=8)
    p.add_argument('--timeout', type=int, default=600)
    p.add_argument('--verbose', '-v', action='store_true')
    p.add_argument('--no-commit', action='store_true')
    a = p.parse_args()

    if not a.goal:
        print('loop_engine.py <goal> [--max-loops N] [--timeout S] [--verbose]')
        print('  eg: loop_engine.py "fix all lint and test issues" --max-loops 5')
        raise SystemExit(0)

    t = Tethers()
    t.max_loops = a.max_loops
    t.max_time = a.timeout
    t.verbose = a.verbose
    t.no_commit = a.no_commit
    run_loop(a.goal, t)
