#!/usr/bin/env python3
"""
Omni-Agent 交互式 Shell — 不用记命令，边输边提示

启动:
  python3 shell.py         # 交互模式
  omni shell               # 也支持

功能:
  - Tab 补全 (按 Enter 显示候选)
  - 自然语言输入 (自动路由)
  - 命令历史
  - 实时提示
"""

import json, subprocess, sys, os, readline
from pathlib import Path

ROOT = Path('/var/minis/skills/cycle-agent')
OMNI = ROOT / 'omni.py'
HISTFILE = Path('/var/minis/workspace/.omni_history')
HISTFILE.parent.mkdir(parents=True, exist_ok=True)

COMMANDS = {
    'status': '系统体检',
    'scan': '能力扫描',
    'search': '搜索知识库',
    'route': '路由需求',
    'run': '生成执行计划',
    'phase': '查看阶段资产',
    'dashboard': '生成仪表盘',
    'inspect': '代码审查',
    'domains': '能力域列表',
    'template': '打印模板',
    'scaffold': '创建项目',
    'exec': '执行项目',
    'projects': '项目总览',
    'generate': '项目内出图',
    'gen-image': '一键生图',
    'gen-video': '生成视频',
    'exsearch': '搜索外部文件',
    'cu': '设备控制',
    'mcp': 'MCP 服务器',
    'tool': '系统工具',
    'dev': '开发工具链',
    'shell': '交互模式',
}

DOMAINS = ['data', 'security', 'creative', 'film', 'research', 'documentation']
STYLES = ['ghibli', 'cyberpunk', 'watercolor', 'ink-wash', 'oil-painting', 'pixel',
          'anime', 'vintage', 'minimal', 'cinematic', 'dark-fantasy', 'steampunk', 'ukiyo-e', 'sketch']
CU_CMDS = ['status', 'screen', 'tap', 'tap-xy', 'type', 'key', 'scroll', 'wait']
TOOL_CMDS = ['device', 'location', 'weather', 'speak', 'listen', 'alarm', 'calendar',
             'clip', 'contacts', 'notification', 'photos', 'player']
DEV_CMDS = ['stats', 'test', 'lint', 'format', 'safety', 'clean', 'info', 'find', 'check', 'setup']


class Completer:
    """Tab 补全器"""
    def __init__(self):
        self.matches = []
    
    def complete(self, text, state):
        if state == 0:
            parts = readline.get_line_buffer().split()
            if not parts or (len(parts) == 1 and not text.endswith(' ')):
                # 补全顶层命令
                self.matches = [c for c in COMMANDS if c.startswith(text)]
            elif parts[0] in ('gen-image', 'gen-video') and len(parts) == 2:
                self.matches = [f'--{s}' for s in 
                    ['style', 'count', 'size', 'enhance', 'negative', 'model', 'dry-run', 'project',
                     'from-file', 'compare', 'describe', 'image', 'aspect', 'quality', 'seed', 'steps']
                    if f'--{s}'.startswith(text)]
            elif parts[0] == 'scaffold' and len(parts) == 2:
                self.matches = [d for d in DOMAINS if d.startswith(text)]
            elif parts[0] == 'style' or (len(parts) >= 2 and parts[-2] == '--style'):
                self.matches = [s for s in STYLES if s.startswith(text)]
            elif parts[0] == 'cu' and len(parts) == 2:
                self.matches = [c for c in CU_CMDS if c.startswith(text)]
            elif parts[0] == 'tool' and len(parts) == 2:
                self.matches = [c for c in TOOL_CMDS if c.startswith(text)]
            elif parts[0] == 'dev' and len(parts) == 2:
                self.matches = [c for c in DEV_CMDS if c.startswith(text)]
            elif parts[0] == '--project' or (len(parts) >= 2 and parts[-2] == '--project'):
                # 补全项目目录
                proj_dir = Path('/var/minis/workspace/omni-projects')
                if proj_dir.exists():
                    self.matches = [p.name for p in proj_dir.iterdir() if p.is_dir() and p.name.startswith(text)]
                else:
                    self.matches = []
            else:
                self.matches = []
        try:
            return self.matches[state]
        except IndexError:
            return None


def run_cmd(line):
    """执行命令或自然语言"""
    line = line.strip()
    if not line:
        return
    if line in ('exit', 'quit', 'q'):
        print('bye')
        sys.exit(0)
    
    # 判断是直接命令还是自然语言
    first_word = line.split()[0] if line.split() else ''
    if first_word in COMMANDS or first_word in ('--help', '-h'):
        # 直接执行
        r = subprocess.run([sys.executable, str(OMNI)] + line.split(), 
                          capture_output=True, text=True, timeout=120)
        out = (r.stdout + r.stderr).strip()
        if out:
            print(out[-2000:])
        if r.returncode != 0 and not out:
            print(f'(exit code: {r.returncode})')
    else:
        # 自然语言
        r = subprocess.run([sys.executable, str(OMNI)] + [line],
                          capture_output=True, text=True, timeout=120)
        out = (r.stdout + r.stderr).strip()
        if out:
            print(out[-2000:])


def show_help():
    """显示分类帮助"""
    print(f'\n{"="*50}')
    print(f'  Omni-Agent Shell — 输入命令或直接说话')
    print(f'  Tab 补全 / 方向键历史 / exit 退出')
    print(f'{"="*50}')
    print()
    
    groups = [
        ('🎨 生图/视频', ['gen-image', 'gen-video', 'generate']),
        ('📋 项目工作区', ['scaffold', 'exec', 'projects', 'inspect']),
        ('🔍 检索/辅助', ['search', 'exsearch', 'route', 'run', 'domains', 'template', 'phase', 'status', 'scan']),
        ('📱 设备控制', ['cu', 'tool']),
        ('🔧 开发', ['dev', 'mcp']),
        ('🖥️ 系统', ['dashboard', 'shell']),
    ]
    
    for title, cmds in groups:
        print(f'  {title}')
        for c in cmds:
            desc = COMMANDS.get(c, '')
            print(f'    {c:15s} {desc}')
        print()
    
    print(f'  💡 直接说中文也行:')
    print(f'    "画一只猫" → gen-image')
    print(f'    "项目怎么样" → projects --stats')
    print(f'    "体检一下" → status')
    print()


def main():
    # 设置 readline
    histfile = str(HISTFILE)
    try:
        readline.read_history_file(histfile)
    except FileNotFoundError:
        pass
    readline.set_history_length(100)
    readline.set_completer(Completer().complete)
    readline.parse_and_bind('tab: complete')
    
    # 首次启动显示帮助
    if '-q' not in sys.argv:
        show_help()
    
    while True:
        try:
            line = input('➤ ').strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        
        if line:
            readline.add_history(line)
            run_cmd(line)
    
    readline.write_history_file(histfile)
    print('bye')


if __name__ == '__main__':
    main()
