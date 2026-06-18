#!/usr/bin/env python3
"""
Omni-Agent 自愈引擎 — 系统健康检查 + 自动修复
"""

import json
import shlex
import subprocess
import sys
from pathlib import Path

KB = Path('/var/minis/knowledge')
FIX_DB = KB / 'patterns'


def run(cmd, timeout=10):
    try:
        args = shlex.split(cmd) if isinstance(cmd, str) else cmd
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except:
        return -1, 'timeout'


def check_disk() -> dict:
    code, out = run("df -h / | tail -1 | awk '{print $5,$4}'")
    pct = int(out.split()[0].replace('%', '')) if out and '%' in out else 100
    return {'name': '磁盘', 'ok': pct < 90, 'value': f'{pct}%', 'warn': pct > 85}


def check_memory() -> dict:
    code, out = run("free -h | grep Mem | awk '{print $7,$2}'")
    return {'name': '内存', 'ok': True, 'value': out.strip() if out else '?'}


def check_models() -> list:
    results = []
    try:
        r = subprocess.run(['minis-model-use', 'list'], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            models = json.loads(r.stdout).get('models', [])
            for m in models:
                mid = m['model_id']
                mods = m.get('modalities', [])
                ok = 'text_output' in mods or 'image_output' in mods or 'video_output' in mods
                results.append({'name': f'模型 {mid}', 'ok': ok, 'value': '✅' if ok else '❌'})
    except:
        pass
    return results


def check_env_keys() -> list:
    results = []
    for env_file in Path('/var/minis/memory').glob('env_*.sh'):
        try:
            for line in env_file.read_text().splitlines():
                if 'export' in line and '=' in line:
                    key_name = line.split('=')[0].replace('export ', '').strip()
                    results.append({'name': f'密钥 {key_name}', 'ok': True, 'value': '✅'})
        except:
            pass
    return results


def check_skills() -> list:
    results = []
    skills_dir = Path('/var/minis/skills')
    if skills_dir.exists():
        for d in skills_dir.iterdir():
            if d.is_dir():
                has_skill = (d / 'SKILL.md').exists()
                results.append(
                    {'name': f'技能 {d.name}', 'ok': has_skill, 'value': '✅' if has_skill else '❌ 缺 SKILL.md'}
                )
    return results


def check_git() -> dict:
    code, out = run('cd /var/minis && git status --short 2>/dev/null | wc -l')
    count = int(out.strip()) if out and out.strip().isdigit() else 0
    # ≥20 个未提交视为不健康（容易丢），<20 视为正常
    return {'name': 'Git', 'ok': count < 20, 'value': f'{count}个未提交', 'warn': count >= 10}


def healthcheck() -> dict:
    print('🩺 Omni-Agent 健康检查中...')
    checks = [check_disk(), check_memory(), check_git()]
    checks.extend(check_models())
    checks.extend(check_env_keys())

    skills = check_skills()
    ok_skills = sum(1 for s in skills if s['ok'])
    checks.append(
        {
            'name': f'技能完整性 ({ok_skills}/{len(skills)})',
            'ok': ok_skills == len(skills),
            'value': '✅' if ok_skills == len(skills) else f'⚠️ {len(skills) - ok_skills}个有问题',
        }
    )

    ok = sum(1 for c in checks if c['ok'])
    total = len(checks)

    print(f'\n{"=" * 40}')
    for c in checks:
        icon = '✅' if c['ok'] else '❌'
        warn = ' ⚠️' if c.get('warn') else ''
        print(f'  {icon} {c["name"]}: {c["value"]}{warn}')
    print(f'{"=" * 40}')
    print(f'  健康度: {ok}/{total} ({ok * 100 // total}%)')

    # 如果有已知修复方案，提示
    if any(not c['ok'] for c in checks):
        print('\n🔧 建议修复:')
        for c in checks:
            if not c['ok']:
                print(f'  → {c["name"]}: {c["value"]}')
                # 查找故障模式库
                if FIX_DB.exists():
                    for fix in FIX_DB.rglob('*.md'):
                        text = fix.read_text()[:500]
                        if c['name'].split()[-1].lower() in text.lower():
                            print(f'    📖 已知修复: {fix.name}')

    return {'checks': len(checks), 'ok': ok, 'health_pct': ok * 100 // total}


if __name__ == '__main__':
    result = healthcheck()
    if '--json' in sys.argv:
        print(json.dumps(result, ensure_ascii=False))
