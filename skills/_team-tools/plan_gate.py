#!/usr/bin/env python3
"""
Plan Gate — 大型项目执行前强制写计划，执行后逐条勾销。

用法:
  python3 plan_gate.py init "目标描述"    # 初始化计划
  python3 plan_gate.py add "步骤描述"     # 添加步骤
  python3 plan_gate.py done [序号]       # 标记完成
  python3 plan_gate.py status           # 查看进度
  python3 plan_gate.py check            # 检查是否全部完成
"""

import json, sys, os
from pathlib import Path
from datetime import datetime

PLAN_FILE = Path('/var/minis/workspace/.plan.json')

def init(goal):
    plan = {
        'goal': goal,
        'created': datetime.now().isoformat(),
        'steps': [],
        'done': [],
    }
    PLAN_FILE.parent.mkdir(parents=True, exist_ok=True)
    PLAN_FILE.write_text(json.dumps(plan, ensure_ascii=False, indent=2))
    print(f'📋 计划已创建: {goal}')
    print(f'   用 plan_gate.py add "步骤" 添加步骤')

def add(desc):
    if not PLAN_FILE.exists():
        print('❌ 还没有计划，先执行 init')
        return
    plan = json.loads(PLAN_FILE.read_text())
    plan['steps'].append({'id': len(plan['steps'])+1, 'desc': desc, 'done': False})
    PLAN_FILE.write_text(json.dumps(plan, ensure_ascii=False, indent=2))
    print(f'  ➕ 步骤 {len(plan["steps"])}: {desc}')

def done(idx=None):
    if not PLAN_FILE.exists():
        print('❌ 没有计划')
        return
    plan = json.loads(PLAN_FILE.read_text())
    if idx is None:
        # 标记第一个未完成的
        for s in plan['steps']:
            if not s['done']:
                s['done'] = True
                plan['done'].append(s['id'])
                break
    else:
        idx = int(idx)
        for s in plan['steps']:
            if s['id'] == idx:
                s['done'] = True
                plan['done'].append(idx)
                break
    PLAN_FILE.write_text(json.dumps(plan, ensure_ascii=False, indent=2))
    show_status(plan, brief=True)

def status():
    if not PLAN_FILE.exists():
        print('📋 当前没有活跃计划')
        return
    plan = json.loads(PLAN_FILE.read_text())
    show_status(plan)

def show_status(plan, brief=False):
    total = len(plan['steps'])
    done_count = len(plan['done'])
    pct = int(done_count / total * 100) if total > 0 else 0
    
    if brief:
        print(f'  📊 [{">"*done_count}{"·"*(total-done_count)}] {done_count}/{total} ({pct}%)')
        return
    
    print(f'\n{"="*50}')
    print(f'  🎯 目标: {plan["goal"]}')
    print(f'  📊 进度: {done_count}/{total} ({pct}%)')
    print(f'  {"="*50}')
    for s in plan['steps']:
        mark = '✅' if s['done'] else '⬜'
        print(f'  {mark} [{s["id"]}] {s["desc"]}')
    print(f'  {"="*50}\n')

def check():
    """检查是否全部完成，用于 gate 判断"""
    if not PLAN_FILE.exists():
        print('❌ FAIL: 没有计划')
        return False
    plan = json.loads(PLAN_FILE.read_text())
    total = len(plan['steps'])
    done_count = len(plan['done'])
    if total == 0:
        print('❌ FAIL: 计划为空')
        return False
    if done_count >= total:
        print(f'✅ PASS: 全部完成 ({done_count}/{total})')
        return True
    else:
        print(f'❌ FAIL: 还有 {total - done_count} 步未完成')
        show_status(plan)
        return False

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    cmd = sys.argv[1]
    arg = sys.argv[2] if len(sys.argv) > 2 else ''
    
    if cmd == 'init': init(arg or input('目标: '))
    elif cmd == 'add': add(arg or input('步骤: '))
    elif cmd == 'done': done(arg if arg else None)
    elif cmd == 'status': status()
    elif cmd == 'check': sys.exit(0 if check() else 1)
    else: print(f'未知命令: {cmd}')
