#!/usr/bin/env python3
"""
Computer Use — 通过 Android AccessibilityService 控制手机

依赖:
  android-a11y-cli (需要启用 AccessibilityService)
  android-shizuku-cli (可选，增强权限操作)

用法:
  python3 computer_use.py screen           查看屏幕内容
  python3 computer_use.py tap <text>        点击文字
  python3 computer_use.py tap-xy <x> <y>    点击坐标
  python3 computer_use.py type <text>       输入文字
  python3 computer_use.py key <key>         按物理键 (home/back/enter/del)
  python3 computer_use.py scroll <dir>      滚动 (up/down/left/right)
  python3 computer_use.py wait <text>       等待文字出现
  python3 computer_use.py cu "<指令>"        自治模式: 截图→分析→操作→确认
  python3 computer_use.py status            检查服务状态
"""

import json, subprocess, sys, tempfile, time, re
from pathlib import Path

A11Y = ['android-a11y-cli', '--compact']
ROOT = Path('/var/minis/skills/cycle-agent')


def run(cmd, timeout=30):
    """执行命令，返回 JSON 结果"""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if r.returncode != 0:
            return {'ok': False, 'error': {'code': 'EXEC_ERROR', 'message': (r.stderr or r.stdout)[:300]}}
        try:
            data = json.loads(r.stdout)
            return data
        except json.JSONDecodeError:
            return {'ok': False, 'error': {'code': 'PARSE_ERROR', 'message': r.stdout[:300]}}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': {'code': 'TIMEOUT', 'message': f'命令超时 ({timeout}s)'}}


def _service_ok():
    """返回 True 如果 AccessibilityService 已启用"""
    r = subprocess.run(['android-a11y-cli', 'service', 'ping'], capture_output=True, text=True, timeout=10)
    out = (r.stdout + r.stderr).lower()
    return 'not running' not in out and ('true' in out or 'ok' in out)


def check_service():
    ok = _service_ok()
    if not ok:
        print('❌ AccessibilityService 未启用。请在手机设置中开启：')
        print('   设置 → 无障碍 → 已安装的应用 → Minis → 开启开关')
        print('   [打开无障碍设置](minis://settings/permissions)')
    return ok


def cmd_status():
    ok = _service_ok()
    if ok:
        print('✅ AccessibilityService 已启用')
    else:
        print('❌ AccessibilityService 未启用')
        print('   设置 → 无障碍 → 已安装的应用 → Minis → 开启开关')
    return ok


def cmd_screen():
    """截图 + dump 屏幕结构"""
    # 截屏
    ss = run(A11Y + ['ui', 'screenshot'])
    if ss.get('ok'):
        path = ss['data'].get('path', '')
        if path:
            print(f'📸 截图: {path}')
        else:
            print('⚠️ 截图成功但路径为空')
    else:
        print(f'⚠️ 截图失败: {ss.get("error",{}).get("message","")}')

    # Dump 屏幕
    dump = run(A11Y + ['ui', 'dump'])
    if dump.get('ok'):
        data = dump.get('data', {})
        if not data:
            print('📄 屏幕文本: (无数据)')
            return
        # 提取文本
        texts = []
        def extract(nodes):
            for n in (nodes or []):
                if isinstance(n, dict):
                    t = n.get('text', '') or n.get('contentDescription', '')
                    if t:
                        texts.append(t)
                    extract(n.get('children', []))
        extract([data] if isinstance(data, dict) else data)
        
        # 去重取前 60
        seen = set()
        unique = []
        for t in texts:
            if t not in seen:
                seen.add(t)
                unique.append(t)
        
        if unique:
            print(f'📄 屏幕文本 ({len(unique)} 项):')
            for i, t in enumerate(unique[:60], 1):
                print(f'  {i}. {t}')
        else:
            print('📄 屏幕文本: (无文字元素)')
        
        # 打印精简结构
        print(f'\n🔍 完整结构: 使用 "cu find <text>" 精确定位')
    else:
        print(f'⚠️ Dump 失败: {dump.get("error",{}).get("message","")}')


def cmd_tap(target_text):
    """点击包含文字的元素"""
    if not target_text.strip():
        print('❌ 请输入要点击的文字: cu tap <文本>')
        return
    r = run(A11Y + ['tap', 'text', target_text])
    if r.get('ok'):
        print(f'👆 已点击: "{target_text}"')
    else:
        print(f'❌ 点击失败: {r.get("error",{}).get("message","")}')
        print('  tip: 尝试 tap-xy <x> <y> 用坐标点击')


def cmd_tap_xy(x, y):
    """点击坐标"""
    if x == 0 and y == 0:
        print('❌ 请输入有效坐标: cu tap-xy <x> <y>')
        return
    r = run(A11Y + ['tap', 'xy', str(x), str(y)])
    if r.get('ok'):
        print(f'👆 已点击坐标 ({x}, {y})')
    else:
        print(f'❌ 点击失败: {r.get("error",{}).get("message","")}')


def cmd_type(text):
    """输入文字"""
    if not text.strip():
        print('❌ 请输入要输入的文字: cu type <文本>')
        return
    r = run(A11Y + ['input', 'text', text])
    if r.get('ok'):
        print(f'⌨️ 已输入: "{text}"')
    else:
        print(f'❌ 输入失败: {r.get("error",{}).get("message","")}')


def cmd_key(keyname):
    """按物理键"""
    r = run(A11Y + ['input', 'key', keyname])
    if r.get('ok'):
        print(f'🔑 按键: {keyname}')
    else:
        print(f'❌ 按键失败: {r.get("error",{}).get("message","")}')


def cmd_scroll(direction='down'):
    """滚动"""
    r = run(A11Y + ['scroll', 'to-text', direction])
    if r.get('ok'):
        print(f'📜 已滚动: {direction}')
    else:
        print(f'❌ 滚动失败: {r.get("error",{}).get("message","")}')


def cmd_wait(text):
    """等待文字出现"""
    r = run(A11Y + ['wait', 'appear', text, '--timeout', '15'])
    if r.get('ok'):
        print(f'✅ 文字已出现: "{text}"')
        return True
    else:
        print(f'⏰ 等待超时: "{text}"')
        return False


def summarize_screen(dump_data):
    """从 dump 数据提取可读的屏幕摘要"""
    texts = []
    clickable = []
    def walk(nodes, depth=0):
        for n in (nodes or []):
            t = n.get('text', '')
            cls = n.get('class_name', '')
            bounds = n.get('bounds', None)
            click = n.get('clickable', False) or n.get('long_clickable', False)
            if t:
                texts.append(t)
                if click and bounds:
                    cx = (bounds[0] + bounds[2]) // 2
                    cy = (bounds[1] + bounds[3]) // 2
                    clickable.append({'text': t, 'x': cx, 'y': cy, 'class': cls.split('.')[-1]})
            walk(n.get('children', []), depth+1)
    
    data = dump_data.get('data', dump_data)
    walk([data] if isinstance(data, dict) and 'children' in data else (data if isinstance(data, list) else [data]))
    
    # 去重
    seen = set()
    unique = [t for t in texts if t not in seen and not seen.add(t)]
    
    return {'texts': unique[:80], 'clickable': clickable[:30]}


def llm_analyze_screen(summary, instruction):
    """调用 LLM 分析屏幕并决定下一步操作"""
    clickable_str = '\n'.join(f"  [{c['x']},{c['y']}] {c['text']} ({c['class']})" for c in summary['clickable'])
    texts_str = '\n'.join(f"  {t}" for t in summary['texts'])
    
    prompt = f"""You are a Computer Use agent controlling an Android phone.

Screen content visible:
{texts_str}

Clickable elements (with coordinates):
{clickable_str if clickable_str else '  (none identified)'}

User instruction: {instruction}

Decide the next action. Reply in JSON format with ONE of these structures:
- {{"action": "tap_text", "text": "exact text on button"}}
- {{"action": "tap_xy", "x": 500, "y": 1200}}
- {{"action": "type", "text": "text to input"}}
- {{"action": "key", "key": "home/back/enter/del"}}
- {{"action": "scroll", "direction": "up/down"}}
- {{"action": "wait", "text": "text to wait for"}}
- {{"action": "done", "result": "task completed"}}
- {{"action": "fail", "reason": "what went wrong"}}

Reply ONLY the JSON, no other text."""
    
    payload = json.dumps({
        'messages': [
            {'role': 'system', 'content': 'You are a Computer Use agent. Reply ONLY valid JSON.'},
            {'role': 'user', 'content': prompt}
        ]
    })
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    f.write(payload); f.close()
    try:
        r = subprocess.run(['minis-model-use', 'run', '--model', 'deepseek-v4-flash', '--input', f.name],
                    capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            d = json.loads(r.stdout)
            text = d.get('text', '').strip()
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
    finally:
        if os.path.exists(f.name): os.unlink(f.name)
    return None


def cmd_cu(instruction):
    """自治模式：截图→分析→操作→确认→循环"""
    if not instruction.strip():
        print('❌ 请输入指令: cu "<指令>"')
        return
    if not check_service():
        return
    
    max_steps = 10
    fail_count = 0
    step = 0
    result = None
    
    print(f'🎯 目标: {instruction}')
    print(f'⏱  最大步数: {max_steps}')
    print()
    
    while step < max_steps:
        step += 1
        print(f'--- Step {step}/{max_steps} ---')
        
        # 1. 截图
        ss = run(A11Y + ['ui', 'screenshot'])
        if ss.get('ok'):
            path = ss['data'].get('path', '')
            if path:
                print(f'  📸 截图已保存')
        
        # 2. Dump 屏幕
        dump = run(A11Y + ['ui', 'dump'])
        if not dump.get('ok'):
            print(f'  ❌ Dump 失败: {dump.get("error",{}).get("message","")}')
            break
        
        summary = summarize_screen(dump)
        print(f'  📄 可见 {len(summary["texts"])} 个文本, {len(summary["clickable"])} 个可点击')
        
        # 3. LLM 分析
        decision = llm_analyze_screen(summary, instruction)
        if not decision:
            print(f'  ❌ LLM 分析失败')
            break
        
        action = decision.get('action', '')
        print(f'  🤖 决策: {json.dumps(decision, ensure_ascii=False)}')
        
        # 4. 执行操作
        success = False
        if action == 'tap_text':
            r = run(A11Y + ['tap', 'text', decision.get('text', '')])
            success = r.get('ok', False)
        elif action == 'tap_xy':
            r = run(A11Y + ['tap', 'xy', str(decision.get('x', 0)), str(decision.get('y', 0))])
            success = r.get('ok', False)
        elif action == 'type':
            r = run(A11Y + ['input', 'text', decision.get('text', '')])
            success = r.get('ok', False)
        elif action == 'key':
            r = run(A11Y + ['input', 'key', decision.get('key', 'enter')])
            success = r.get('ok', False)
        elif action == 'scroll':
            r = run(A11Y + ['scroll', 'to-text', decision.get('direction', 'down')])
            success = r.get('ok', False)
        elif action == 'wait':
            r = run(A11Y + ['wait', 'appear', decision.get('text', ''), '--timeout', '8'])
            success = r.get('ok', False)
        elif action == 'done':
            print(f'\n✅ 完成: {decision.get("result", "")}')
            result = decision.get('result', 'completed')
            break
        elif action == 'fail':
            print(f'\n❌ 失败: {decision.get("reason", "未知")}')
            result = f'failed: {decision.get("reason", "unknown")}'
            break
        
        if not success:
            print(f'  ⚠️ 操作可能失败')
            fail_count += 1
            if fail_count >= 3:
                print(f'  ❌ 连续 {fail_count} 次失败，终止执行')
                break
        else:
            fail_count = 0
        
        time.sleep(1)  # 等待 UI 更新
    
    if step >= max_steps:
        print(f'\n⏰ 达到最大步数 ({max_steps})')
    
    print(f'\n📊 执行结束 (步数: {step})')


def main():
    if not sys.argv[1:]:
        print(__doc__.strip())
        return
    
    cmd = sys.argv[1]
    args = sys.argv[2:]
    
    # 初始化检查（cu / tap / type / scroll / wait 需要 service）
    if cmd in ('cu', 'computer-use', 'tap', 'tap-xy', 'type', 'key', 'scroll', 'wait', 'screen'):
        if not check_service():
            return
    
    if cmd in ('--help', '-h'):
        print(__doc__.strip())
    elif cmd == 'status':
        cmd_status()
    elif cmd == 'screen':
        cmd_screen()
    elif cmd == 'tap':
        cmd_tap(' '.join(args) if args else '')
    elif cmd == 'tap-xy':
        cmd_tap_xy(args[0] if args else 0, args[1] if len(args) > 1 else 0)
    elif cmd == 'type':
        cmd_type(' '.join(args) if args else '')
    elif cmd == 'key':
        cmd_key(args[0] if args else 'enter')
    elif cmd == 'scroll':
        cmd_scroll(args[0] if args else 'down')
    elif cmd == 'wait':
        cmd_wait(' '.join(args) if args else '')
    elif cmd in ('cu', 'computer-use'):
        cmd_cu(' '.join(args) if args else '')
    else:
        print(f'未知命令: {cmd}')
        print(__doc__.strip())


if __name__ == '__main__':
    main()
