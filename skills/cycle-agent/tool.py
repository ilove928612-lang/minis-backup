#!/usr/bin/env python3
"""
Omni-Agent 工具链 — Android 系统工具的统一 CLI 封装

用法:
  python3 tool.py <工具> [参数]

工具:
  alarm          设置闹钟/计时器
  calendar       日历事件 (list/create)
  clip           剪贴板 (get/set)
  contacts       联系人 (search)
  device         设备信息
  location       当前位置
  notification   通知 (send/list)
  photos         照片查询
  player         音频播放
  speak          文字转语音
  listen         语音转文字
  weather        天气预报

例:
  python3 tool.py device
  python3 tool.py weather 39.9 116.4
  python3 tool.py speak "你好"
  python3 tool.py alarm schedule 08:00 --label "起床"
  python3 tool.py calendar list --start 2026-06-18
"""

import json
import subprocess
import sys


def run(cmd, timeout=15):
    """执行命令并返回 JSON 结果"""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if r.returncode == 0 and r.stdout.strip():
            try:
                return json.loads(r.stdout)
            except json.JSONDecodeError:
                return {'ok': True, 'raw': r.stdout.strip()[:500]}
        return {'ok': False, 'error': r.stderr[:200] or r.stdout[:200]}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': f'timeout ({timeout}s)'}
    except Exception as e:
        return {'ok': False, 'error': str(e)}


def cmd_device():
    d = run(['android-device', 'all'], 10)
    if d.get('ok'):
        dd = d.get('data', d)
        print(f'设备: {dd.get("device", {}).get("manufacturer", "?")} {dd.get("device", {}).get("model", "?")}')
        print(f'系统: Android {dd.get("device", {}).get("android_version", "?")}')
        print(f'电池: {dd.get("battery", {}).get("level", "?")}% ({dd.get("battery", {}).get("status", "?")})')
        print(f'存储: 已用 {dd.get("storage", {}).get("used", "?")} / 总计 {dd.get("storage", {}).get("total", "?")}')
    else:
        # fallback to shizuku
        r = subprocess.run(['android-shizuku-cli', 'device', 'info'], capture_output=True, text=True, timeout=10)
        print(r.stdout[:1000] if r.stdout else '设备信息获取失败')


def cmd_location():
    d = run(['android-location', 'current'], 10)
    if d.get('ok'):
        data = d.get('data', d)
        lat = data.get('latitude', '?')
        lon = data.get('longitude', '?')
        addr = data.get('address', '')
        print(f'位置: {lat}, {lon}')
        if addr:
            print(f'地址: {addr}')
    else:
        print(f'位置获取失败: {d.get("error", "")}')


def cmd_weather(args):
    if len(args) < 2:
        print('用法: tool.py weather <lat> <lon>')
        return
    d = run(['android-weather', args[0], args[1]], 10)
    if d.get('ok'):
        data = d.get('data', d)
        current = data.get('current', {})
        print(f'🌤  天气 ({data.get("timezone", "?")})')
        print(f'   当前: {current.get("temperature", "?")}°C, {current.get("condition", "?")}')
        print(f'   体感: {current.get("apparentTemperature", "?")}°C')
        print(f'   湿度: {current.get("humidity", "?")}%  风速: {current.get("windSpeed", "?")}km/h')
        daily = data.get('daily', [])
        if daily:
            print('\n  未来 7 天:')
            for d in daily[:5]:
                print(
                    f'    {d.get("day", "?")}: {d.get("tempLow", "?")}-{d.get("tempHigh", "?")}°C {d.get("condition", "?")}'
                )
    else:
        print(f'天气获取失败: {d.get("error", "")}')


def cmd_speak(args):
    if not args:
        print('用法: tool.py speak <文本> [--rate F] [--pitch F]')
        return
    text = ' '.join([a for a in args if not a.startswith('--')])
    extra = [a for a in args if a.startswith('--')]
    r = subprocess.run(['android-speak', text, *extra], capture_output=True, text=True, timeout=30)
    if r.returncode == 0:
        print(f'🔊 播放中: "{text[:50]}{"..." if len(text) > 50 else ""}"')
    else:
        print(f'播放失败: {(r.stdout + r.stderr)[:200]}')


def cmd_listen():
    print('🎤 聆听中... (5秒超时)')
    r = subprocess.run(['android-speech', 'listen', '--timeout', '5'], capture_output=True, text=True, timeout=15)
    if r.returncode == 0:
        try:
            d = json.loads(r.stdout)
            if isinstance(d, dict) and d.get('text'):
                print(f'📝 识别结果: {d["text"]}')
                return
        except:
            pass
        print(f'📝 识别结果: {r.stdout.strip()[:200]}')
    else:
        print(f'聆听失败: {(r.stdout + r.stderr)[:200]}')


def cmd_alarm(args):
    if not args:
        print('用法: tool.py alarm schedule <HH:MM> --label <L>')
        print('     tool.py alarm timer <秒> --label <L>')
        return
    r = subprocess.run(['android-alarm', *args], capture_output=True, text=True, timeout=10)
    if r.returncode == 0:
        print('⏰ 闹钟/计时器已设置')
        if r.stdout.strip():
            print(r.stdout.strip()[:200])
    else:
        print(f'设置失败: {(r.stdout + r.stderr)[:200]}')


def cmd_calendar(args):
    if not args or args[0] == '--help':
        print('用法: tool.py calendar list [--start YYYY-MM-DD] [--max N]')
        print('     tool.py calendar create --title <T> --start <ISO>')
        return
    r = subprocess.run(['android-calendar', *args], capture_output=True, text=True, timeout=15)
    if r.returncode == 0 and r.stdout.strip():
        try:
            d = json.loads(r.stdout)
            if isinstance(d, list):
                for ev in d[:10]:
                    title = ev.get('title', '?')
                    start = ev.get('start', '?')
                    print(f'  {start[:16]:16s} {title}')
                return
        except:
            pass
        print(r.stdout.strip()[:2000])
    else:
        print(f'日历操作失败: {(r.stdout + r.stderr)[:200]}')


def cmd_clip(args):
    if not args or args[0] == 'get':
        r = subprocess.run(['android-clipboard', 'get'], capture_output=True, text=True, timeout=5)
        print(f'📋 剪贴板: {r.stdout.strip()[:500]}')
    elif args[0] == 'set' and len(args) > 1:
        txt = ' '.join(args[1:])
        subprocess.run(['android-clipboard', 'set', txt], capture_output=True, text=True, timeout=5)
        print(f'📋 已写入剪贴板 ({len(txt)} 字)')
    else:
        print('用法: tool.py clip get / tool.py clip set <text>')


def cmd_contacts(args):
    if not args:
        print('用法: tool.py contacts <关键词>')
        return
    query = ' '.join(args)
    r = subprocess.run(['android-contacts', 'search', query, '--max', '10'], capture_output=True, text=True, timeout=10)
    if r.returncode == 0 and r.stdout.strip():
        try:
            d = json.loads(r.stdout)
            if isinstance(d, list):
                for c in d:
                    name = c.get('displayName', c.get('name', '?'))
                    phones = c.get('phoneNumbers', c.get('phones', []))
                    phone = phones[0] if phones else ''
                    print(f'  {name:20s} {phone}')
                return
        except:
            pass
        print(r.stdout.strip()[:1000])
    else:
        print(f'搜索失败: {(r.stdout + r.stderr)[:200]}')


def cmd_notification(args):
    if args and args[0] == 'send':
        title = ''
        body = ''
        for i, a in enumerate(args):
            if a == '--title' and i + 1 < len(args):
                title = args[i + 1]
            if a == '--body' and i + 1 < len(args):
                body = args[i + 1]
        if title:
            r = subprocess.run(
                ['android-notification', 'send', '--title', title, '--body', body],
                capture_output=True,
                text=True,
                timeout=10,
            )
            print(f'🔔 通知已发送: {title}' if r.returncode == 0 else f'发送失败: {(r.stdout + r.stderr)[:200]}')
            return
    if args and args[0] == 'clear':
        subprocess.run(['android-notification', 'clear'], capture_output=True, text=True, timeout=5)
        print('🔔 通知已清除')
        return
    r = subprocess.run(['android-notification', 'list', '--max', '10'], capture_output=True, text=True, timeout=10)
    if r.returncode == 0 and r.stdout.strip():
        try:
            d = json.loads(r.stdout)
            if isinstance(d, list):
                for n in d[:10]:
                    t = n.get('title', '?')
                    b = n.get('text', n.get('body', ''))
                    app = n.get('packageName', n.get('app', ''))
                    print(f'  [{app}] {t}: {b[:50]}')
                return
        except:
            pass
        print(r.stdout.strip()[:1000])
    else:
        print('暂无通知或获取失败')


def cmd_photos(args=None):
    r = subprocess.run(['android-photos', 'list', '--max', '12'], capture_output=True, text=True, timeout=15)
    if r.returncode == 0 and r.stdout.strip():
        try:
            d = json.loads(r.stdout)
            if isinstance(d, list):
                for p in d[:12]:
                    name = p.get('displayName', p.get('name', '?'))
                    date = p.get('dateTaken', p.get('date', ''))[:10]
                    size = p.get('size', 0) // 1024
                    print(f'  {date:12s} {name:30s} ({size}KB)')
                return
        except:
            pass
        print(r.stdout.strip()[:2000])
    else:
        # Try near-location mode
        print('照片获取失败, 尝试位置搜索...')
        r2 = subprocess.run(['android-photos', 'stats'], capture_output=True, text=True, timeout=15)
        print(r2.stdout.strip()[:500] if r2.stdout else '无照片数据')


def cmd_player(args):
    if not args:
        print('用法: tool.py player play <路径>')
        print('     tool.py player pause/resume/stop/status')
        return
    cmd = args[0]
    extra = args[1:]
    r = subprocess.run(['android-player', cmd, *extra], capture_output=True, text=True, timeout=30)
    out = (r.stdout + r.stderr).strip()[:300]
    print(f'🎵 {out}' if out else f'🎵 {cmd}')


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('--help', '-h'):
        print(__doc__.strip())
        return

    tool = sys.argv[1]
    args = sys.argv[2:]

    handlers = {
        'device': cmd_device,
        'location': cmd_location,
        'weather': lambda: cmd_weather(args),
        'speak': lambda: cmd_speak(args),
        'listen': cmd_listen,
        'alarm': lambda: cmd_alarm(args),
        'calendar': lambda: cmd_calendar(args),
        'clip': lambda: cmd_clip(args),
        'contacts': lambda: cmd_contacts(args),
        'notification': lambda: cmd_notification(args),
        'photos': cmd_photos,
        'player': lambda: cmd_player(args),
    }

    fn = handlers.get(tool)
    if fn:
        fn()
    else:
        print(f'未知工具: {tool}')
        print(__doc__.strip())


if __name__ == '__main__':
    main()
