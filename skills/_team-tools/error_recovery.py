#!/usr/bin/env python3
"""
Error Recovery — 工具调用失败后自动重试和降级。

用法:
  python3 error_recovery.py retry <命令> [--max N]  # 失败重试，最多 N 次
  python3 error_recovery.py run <命令>              # 单次执行+错误分类
  python3 error_recovery.py safe <命令>             # 安全执行（超时保护）
"""

import subprocess, sys, json, time, os, traceback
from pathlib import Path

TIMEOUT = 120
MAX_RETRIES = 3

def classify_error(stderr: str) -> str:
    """错误分类"""
    e = stderr.lower()
    if 'timeout' in e:
        return 'timeout'
    if 'connection' in e or 'resolve' in e or 'network' in e:
        return 'network'
    if 'permission' in e or 'denied' in e:
        return 'permission'
    if 'not found' in e or 'no such file' in e:
        return 'not_found'
    if 'syntaxerror' in e or 'indentationerror' in e or 'syntax error' in e:
        return 'syntax'
    if 'importerror' in e or 'modulenotfounderror' in e:
        return 'missing_dep'
    if 'typeerror' in e or 'valueerror' in e or 'keyerror' in e:
        return 'runtime_error'
    return 'unknown'

def suggest_fix(category: str, stderr: str) -> str:
    """给出修复建议"""
    fixes = {
        'timeout': '命令超时，试试加 timeout 参数或拆成小步',
        'network': '网络问题，检查 URL 和代理设置，等几秒重试',
        'permission': '权限不足，检查文件权限或用 sudo（如果允许）',
        'not_found': '文件或命令不存在，检查路径',
        'syntax': '语法错误，看报错行号修代码',
        'missing_dep': '缺少依赖，pip install 或 apk add',
        'runtime_error': '运行时错误，看具体报错修逻辑',
    }
    return fixes.get(category, f'未知错误，查看完整报错:\n{stderr[:300]}')

def run_safe(cmd: str, timeout=TIMEOUT) -> dict:
    """安全执行，超时保护"""
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return {
            'code': r.returncode,
            'stdout': (r.stdout or '')[:2000],
            'stderr': (r.stderr or '')[:2000],
            'timed_out': False,
        }
    except subprocess.TimeoutExpired:
        return {
            'code': -1,
            'stdout': '',
            'stderr': f'Timeout ({timeout}s)',
            'timed_out': True,
        }
    except Exception as e:
        return {
            'code': -1,
            'stdout': '',
            'stderr': str(e),
            'timed_out': False,
        }

def retry(cmd: str, max_retries=MAX_RETRIES):
    """失败重试，逐次降级"""
    print(f'  🔄 执行: {cmd[:80]}')
    
    for attempt in range(1, max_retries + 1):
        result = run_safe(cmd)
        
        if result['code'] == 0:
            print(f'  ✅ 成功 (第{attempt}次)')
            if result['stdout']:
                print(f'     {result["stdout"][:200]}')
            return True
        
        category = classify_error(result['stderr'])
        fix = suggest_fix(category, result['stderr'])
        
        if attempt < max_retries:
            print(f'  ❌ 第{attempt}次失败 ({category})')
            print(f'     💡 {fix}')
            
            if category == 'network':
                wait = attempt * 2
                print(f'     ⏳ 等待 {wait}s 后重试...')
                time.sleep(wait)
            elif category == 'timeout':
                print(f'     ⏳ 降级超时至 {TIMEOUT * 2}s...')
                result = run_safe(cmd, timeout=TIMEOUT * 2)
                if result['code'] == 0:
                    print(f'  ✅ 扩展超时后成功')
                    return True
            elif category == 'missing_dep':
                dep = result['stderr'].split("'")[1] if "'" in result['stderr'] else ''
                if dep:
                    print(f'     ⏳ 尝试安装 {dep}...')
                    subprocess.run(f'pip install {dep} 2>/dev/null || apk add py3-{dep} 2>/dev/null', shell=True, timeout=30)
            elif category == 'syntax':
                print(f'     ⛔ 语法错误，需要人工修复，不重试')
                return False
        else:
            print(f'  ❌ 重试 {max_retries} 次均失败')
            print(f'     最后错误: {result["stderr"][:200]}')
            return False
    
    return False

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    
    cmd = sys.argv[2]
    
    if sys.argv[1] == 'retry':
        max_r = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else MAX_RETRIES
        ok = retry(cmd, max_r)
        sys.exit(0 if ok else 1)
    elif sys.argv[1] == 'run':
        result = run_safe(cmd)
        print(json.dumps({k: v for k, v in result.items() if k != 'stdout' and k != 'stderr'}, indent=2))
        if result['code'] != 0:
            print(f"  类别: {classify_error(result['stderr'])}")
            print(f"  建议: {suggest_fix(classify_error(result['stderr']), result['stderr'])}")
        sys.exit(result['code'])
    elif sys.argv[1] == 'safe':
        result = run_safe(cmd)
        if result['code'] == 0:
            print(result['stdout'][:1000])
        else:
            print(f"❌ ({result['code']}) {result['stderr'][:200]}")
            sys.exit(result['code'])
    else:
        print(f'未知命令: {sys.argv[1]}')
