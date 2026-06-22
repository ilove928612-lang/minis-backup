#!/usr/bin/env python3
"""
Omni-Agent 能力注册表 — 自动发现系统所有可用能力
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def discover_tools() -> dict:
    """发现所有可用工具"""
    android_tools = []
    for cmd in [
        'android-alarm',
        'android-calendar',
        'android-clipboard',
        'android-contacts',
        'android-device',
        'android-location',
        'android-notification',
        'android-open',
        'android-photos',
        'android-player',
        'android-speak',
        'android-speech',
        'android-weather',
        'android-shizuku-cli',
        'android-a11y-cli',
        'minis-open',
        'minis-sessions-cli',
        'minis-model-use',
        'minis-config',
    ]:
        if subprocess.run(['which', cmd], capture_output=True).returncode == 0:
            android_tools.append(cmd)

    # 检测模型
    models = []
    try:
        r = subprocess.run(['minis-model-use', 'list'], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            data = json.loads(r.stdout)
            for m in data.get('models', []):
                models.append(
                    {
                        'id': m['model_id'],
                        'modes': m.get('modalities', []),
                        'provider': m.get('instance_label', '?'),
                        'window': m.get('context_window', '?'),
                    }
                )
    except:
        pass

    # 检测 Python 包
    python_pkgs = []
    for pkg in ['numpy', 'pandas', 'scipy', 'matplotlib', 'PIL', 'requests', 'httpx']:
        try:
            __import__(pkg)
            python_pkgs.append(pkg)
        except:
            pass

    # 检测系统工具
    sys_tools = []
    for t in ['ffmpeg', 'imagemagick', 'git', 'curl', 'node', 'jq']:
        if subprocess.run(['which', t], capture_output=True).returncode == 0:
            sys_tools.append(t)

    # 检测技能
    skills = []
    skills_dir = Path('/var/minis/skills')
    if skills_dir.exists():
        for d in skills_dir.iterdir():
            if d.is_dir() and (d / 'SKILL.md').exists():
                skills.append(d.name)

    return {
        'scanned_at': datetime.now().isoformat(),
        'tools': {'android': android_tools, 'system': sys_tools, 'python': python_pkgs},
        'models': models,
        'skills': skills,
        'capabilities': {
            'image_gen': any('image_output' in m.get('modes', []) for m in models),
            'video_gen': any('video_output' in m.get('modes', []) for m in models),
            'voice': 'android-speak' in android_tools,
            'location': 'android-location' in android_tools,
            'system_control': 'android-shizuku-cli' in android_tools,
            'browser': True,
            'code_exec': True,
            'data_science': len(python_pkgs) >= 4,
        },
    }


if __name__ == '__main__':
    capabilities = discover_tools()

    if '--json' in sys.argv:
        print(json.dumps(capabilities, indent=2, ensure_ascii=False))
    else:
        print('🔍 Omni-Agent 能力注册表')
        print(f'扫描时间: {capabilities["scanned_at"]}')
        print(f'\n📡 模型 ({len(capabilities["models"])}个):')
        for m in capabilities['models']:
            modes = ','.join(m['modes'])
            print(f'  {m["id"]} [{modes}] ctx={m["window"]}')
        print(
            f'\n🛠️ 工具: Android={len(capabilities["tools"]["android"])} '
            f'System={len(capabilities["tools"]["system"])} '
            f'Python={len(capabilities["tools"]["python"])}'
        )
        print(f'\n📦 技能 ({len(capabilities["skills"])}个):')
        for s in capabilities['skills']:
            print(f'  ✅ {s}')
        print('\n🎯 能力矩阵:')
        for cap, val in capabilities['capabilities'].items():
            print(f'  {"✅" if val else "❌"} {cap}')
