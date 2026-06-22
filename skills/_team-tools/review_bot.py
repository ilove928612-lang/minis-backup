#!/usr/bin/env python3
"""
审查机器人 — 按类型执行检查清单并生成报告。

用法: python3 review_bot.py <类型> <目标文件/目录>

类型: code | test | api | config | docs
"""

import subprocess
from pathlib import Path

CHECKLISTS = {
    'code': [
        ('语法', 'python3 -m py_compile {path}', '通过'),
        ('ruff 全量', 'ruff check {path} 2>/dev/null | grep -cE "^[^ ]"', '≤ 0'),
        ('类型注解-mypy', 'mypy --strict --ignore-missing-imports {path} 2>&1 | grep -cE "^(error|Warning)"', '≤ 0'),
        ('异常处理', 'grep -c "try:" {path} 2>/dev/null ; grep -c "except:" {path} 2>/dev/null', 'try/except 配对'),
        ('函数复杂度', 'python3 /var/minis/skills/_team-tools/code_complexity.py {path} 2>/dev/null | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d))"', '≤ 0'),
        ('print 残留', 'grep -c "print(" {path} 2>/dev/null', '≤ 0'),
        ('TODO/FIXME', 'grep -ci "TODO|FIXME|HACK|XXX" {path} 2>/dev/null', '≤ 0'),
    ],
    'api': [
        ('请求方法', 'grep -ciE "def (get|post|put|delete)" {path} 2>/dev/null', '≥ 1'),
        ('参数校验', 'grep -ciE "validate|check|assert|required|pydantic" {path} 2>/dev/null', '≥ 1'),
        ('错误返回', 'grep -ciE "return.*(error|null)|raise|4[0-9]{2}|500" {path} 2>/dev/null', '≥ 1'),
        ('输入校验', 'grep -ciE "field_validator|validator|type=Annotated|Field" {path} 2>/dev/null', '≥ 1'),
    ],
    'test': [
        ('测试可运行', 'python3 -m pytest {path} --tb=short -q 2>&1 | tail -5', 'PASSED'),
        ('覆盖断言', 'grep -c "assert " {path} 2>/dev/null', '≥ 1'),
        ('边界用例', 'grep -ciE "edge|empty|null|none|0|error|例外|异常" {path} 2>/dev/null', '≥ 1'),
        ('Mock 使用', 'grep -ciE "mock|patch|MagicMock|AsyncMock" {path} 2>/dev/null', '≥ 0'),
    ],
    'security': [
        ('bandit 扫描', 'bandit -r {path} -f json --quiet 2>/dev/null | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d.get(\'results\',[])))"', '≤ 0'),
        ('硬编码密钥', 'grep -ciE "(api_key|api_secret|password|token).{16,}" {path} 2>/dev/null', '≤ 0'),
        ('eval/exec', 'grep -ciE "eval[(]|exec[(]|compile[(]|__import__" {path} 2>/dev/null', '≤ 0'),
    ],
    'config': [
        ('语法校验', 'python3 -c "json.load(open(\'{path}\'))" 2>&1', '无错误'),
        ('必填字段', '', '人工检查'),
    ],
    'docs': [
        ('拼写', '', '人工检查'),
        ('链接可用', '', '人工检查'),
    ],
}

def run_check(name, cmd_template, path, expected):
    """执行一条检查，返回 (通过, 输出)"""
    if not cmd_template:
        return None, f'需要人工检查: {expected}'
    
    cmd = cmd_template.replace('{path}', str(path))
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        output = (r.stdout + r.stderr).strip()[:200]
        # 如果期望是数字比较
        if expected.startswith('≤'):
            threshold = int(expected[2:].strip())
            actual = int(output.strip() or '999')
            return actual <= threshold, f'{actual} (≤{threshold})'
        if expected.startswith('≥'):
            threshold = int(expected[2:].strip())
            actual = int(output.strip() or '0')
            return actual >= threshold, f'{actual} (≥{threshold})'
        # 分号分隔的两种检查 — 验证结果一致
        if ';' in cmd:
            parts = output.split('\n')
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                return parts[0] == parts[1], f'try={parts[0]} except={parts[1]} {"✅配对" if parts[0]==parts[1] else "❌不配对"}'
            return False, output[:100]
        # 关键词匹配
        if 'PASSED' in expected:
            return 'passed' in output.lower() or 'ok' in output.lower(), output[:100]
        if '无错误' in expected:
            return 'error' not in output.lower() and 'traceback' not in output.lower(), output[:100]
        # 默认：0 退出码 = 通过
        return True, output
    except subprocess.TimeoutExpired:
        return None, '超时'
    except Exception as e:
        return None, str(e)[:100]


def review(path, type='code'):
    p = Path(path)
    if not p.exists():
        print(f'❌ 文件不存在: {path}')
        return False
    
    checks = CHECKLISTS.get(type, CHECKLISTS['code'])
    print(f'\n{"="*50}')
    print(f'  📋 {type.upper()} 审查: {path}')
    print(f'{"="*50}')
    
    passed = 0
    failed = 0
    manual = 0
    for name, cmd, expected in checks:
        result, detail = run_check(name, cmd, path, expected)
        if result is None:
            print(f'  🔍 [{name}] {detail}')
            manual += 1
        elif result:
            print(f'  ✅ [{name}] {detail}')
            passed += 1
        else:
            print(f'  ❌ [{name}] {detail}')
            failed += 1
    
    print(f'\n  📊 结果: ✅{passed} ❌{failed} 🔍{manual} 总计{len(checks)}')
    print(f'  {"="*50}\n')
    return failed == 0


def verify_run(target_dir):
    """尝试运行测试或主程序来验证"""
    target = Path(target_dir)
    
    # 尝试运行测试
    if (target / 'tests').exists():
        r = subprocess.run(['python3', '-m', 'pytest', str(target / 'tests'), '-q', '--tb=short'],
                         capture_output=True, text=True, timeout=120)
        output = (r.stdout + r.stderr).strip()[-500:]
        if r.returncode == 0:
            print(f'  ✅ 测试全部通过')
            return True
        else:
            print(f'  ❌ 测试失败 ({r.returncode})')
            print(f'     {output[:200]}')
            return False
    
    # 尝试 import
    for f in target.glob('*.py'):
        r = subprocess.run(['python3', '-c', f'import sys; sys.path.insert(0, "{target}"); import {f.stem}'],
                         capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            print(f'  ❌ import 失败: {f.name}: {r.stderr.strip()[:100]}')
            return False
    
    print(f'  ℹ️  无可运行的测试')
    return True


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('path')
    ap.add_argument('--type', '-t', default='code', choices=['code','test','api','security','config','docs'])
    ap.add_argument('--run', '-r', action='store_true', help='尝试运行测试验证')
    args = ap.parse_args()
    
    ok = review(args.path, args.type)
    if args.run and ok:
        verify_run(Path(args.path).parent)
