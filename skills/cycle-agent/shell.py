#!/usr/bin/env python3
"""
Omni-Agent 交互式 Shell

启动: omni shell
支持 Tab 补全 / 命令历史 / 自然语言 / 执行计时
"""

import readline
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/var/minis/skills/cycle-agent')
OMNI = ROOT / 'omni.py'
HISTFILE = Path('/var/minis/workspace/.omni_history')
HISTFILE.parent.mkdir(parents=True, exist_ok=True)

COMMANDS = {
    'status': '系统体检', 'scan': '能力扫描', 'search': '搜索知识库',
    'route': '路由需求', 'run': '生成执行计划', 'phase': '查看阶段资产',
    'dashboard': '生成仪表盘', 'inspect': '代码审查', 'domains': '能力域列表',
    'template': '打印模板', 'scaffold': '创建项目', 'exec': '执行项目',
    'projects': '项目总览', 'generate': '项目内出图', 'gen-image': '一键生图',
    'gen-video': '生成视频', 'exsearch': '搜索外部文件', 'cu': '设备控制',
    'mcp': 'MCP 服务器', 'tool': '系统工具', 'dev': '开发工具链', 'shell': '交互模式',
}
DOMAINS = ['data', 'security', 'creative', 'film', 'research', 'documentation']
STYLES = ['ghibli', 'cyberpunk', 'watercolor', 'ink-wash', 'oil-painting', 'pixel',
          'anime', 'vintage', 'minimal', 'cinematic', 'dark-fantasy', 'steampunk', 'ukiyo-e', 'sketch']
CU_CMDS = ['status', 'screen', 'tap', 'tap-xy', 'type', 'key', 'scroll', 'wait']
TOOL_CMDS = ['device', 'location', 'weather', 'speak', 'listen', 'alarm', 'calendar',
             'clip', 'contacts', 'notification', 'photos', 'player']
DEV_CMDS = ['stats', 'test', 'lint', 'format', 'safety', 'clean', 'info', 'find', 'check', 'setup']


class Completer:
    def __init__(self):
        self.matches = []

    def complete(self, text, state):
        if state == 0:
            buf = readline.get_line_buffer()
            parts = buf.split()
            self.matches = []
            if not parts or (len(parts) == 1 and not buf.endswith(' ')):
                self.matches = [c for c in COMMANDS if c.startswith(text)]
            elif parts[0] == 'scaffold' and len(parts) == 2:
                self.matches = [d for d in DOMAINS if d.startswith(text)]
            elif parts[0] == 'cu' and len(parts) == 2:
                self.matches = [c for c in CU_CMDS if c.startswith(text)]
            elif parts[0] == 'tool' and len(parts) == 2:
                self.matches = [c for c in TOOL_CMDS if c.startswith(text)]
            elif parts[0] == 'dev' and len(parts) == 2:
                self.matches = [c for c in DEV_CMDS if c.startswith(text)]
            elif len(parts) >= 2 and parts[-2] == '--project':
                pd = Path('/var/minis/workspace/omni-projects')
                if pd.exists():
                    self.matches = [p.name for p in pd.iterdir() if p.is_dir() and p.name.startswith(text)]
            elif len(parts) >= 2 and parts[-2] == '--style':
                self.matches = [s for s in STYLES if s.startswith(text)]
        try:
            return self.matches[state]
        except IndexError:
            return None


def smart_print(text, max_lines=40):
    """分段打印，长输出按回车继续"""
    lines = text.splitlines()
    if len(lines) <= max_lines:
        print(text)
        return
    for i in range(0, len(lines), max_lines):
        for line in lines[i:i+max_lines]:
            print(line)
        if i + max_lines < len(lines):
            try:
                input('--- 按回车继续 (q 退出) ---')
            except (EOFError, KeyboardInterrupt):
                print()
                break


def run_cmd(line):
    line = line.strip()
    if not line:
        return
    if line in ('exit', 'quit', 'q'):
        print('bye')
        sys.exit(0)

    first_word = line.split()[0] if line.split() else ''
    t0 = time.time()

    if first_word in COMMANDS or first_word.startswith('-'):
        r = subprocess.run([sys.executable, str(OMNI)] + line.split(),
                          capture_output=True, text=True, timeout=300, input='')
        out = (r.stdout + r.stderr).strip()
    else:
        r = subprocess.run([sys.executable, str(OMNI), line],
                          capture_output=True, text=True, timeout=300, input='')
        out = (r.stdout + r.stderr).strip()

    elapsed = time.time() - t0
    if out:
        # 过滤掉 proot 调试输出
        clean = '\n'.join(l for l in out.splitlines() if 'proot' not in l and '__MINIS' not in l and 'talloc' not in l)
        smart_print(clean)
    if r.returncode != 0 and not out:
        print(f'(exit: {r.returncode})')
    if elapsed > 1:
        print(f'  ⏱ {elapsed:.1f}s')


def show_banner():
    groups = [
        ('🎨 生图/视频', ['gen-image', 'gen-video', 'generate']),
        ('📋 项目', ['scaffold', 'exec', 'projects', 'inspect']),
        ('🔍 检索', ['search', 'exsearch', 'route', 'run', 'domains', 'template', 'phase', 'status', 'scan']),
        ('📱 设备', ['cu', 'tool']),
        ('🔧 开发', ['dev', 'mcp']),
        ('💬 系统', ['dashboard', 'shell']),
    ]
    print('\n  Omni-Agent Shell  (22 命令 / Tab 补全 / exit 退出)')
    print(f'  {"─"*46}')
    for title, cmds in groups:
        print(f'  {title}', end='')
        for c in cmds:
            d = COMMANDS.get(c, '')
            print(f'  {c}', end='')
        print()
    print('  💬  直接说中文也行: "画一只猫" / "项目怎么样" / "体检"')
    print()


def main():
    histfile = str(HISTFILE)
    try:
        readline.read_history_file(histfile)
    except FileNotFoundError:
        pass
    readline.set_history_length(200)
    readline.set_completer(Completer().complete)
    readline.parse_and_bind('tab: complete')

    if '-q' not in sys.argv:
        show_banner()

    while True:
        try:
            line = input('➤ ').strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if line:
            readline.add_history(line)
            run_cmd(line)

    try:
        readline.write_history_file(histfile)
    except Exception:
        pass
    print('bye')


if __name__ == '__main__':
    main()
