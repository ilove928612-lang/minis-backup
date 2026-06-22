#!/usr/bin/env python3
"""
Omni-Agent 交互式 Shell — Tab 补全 / 命令历史 / 自然语言 / 执行计时

启动: omni shell
支持补全: 22 命令 + dev(21子命令) + gen-image(23参数) + 项目目录 + 风格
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

# ── 补全索引 ──────────────────────────────────────────────────

COMMANDS = [
    'status',
    'scan',
    'search',
    'route',
    'run',
    'phase',
    'dashboard',
    'inspect',
    'domains',
    'template',
    'scaffold',
    'exec',
    'projects',
    'generate',
    'gen-image',
    'gen-video',
    'exsearch',
    'cu',
    'mcp',
    'tool',
    'dev',
    'shell',
    'help',
]

DEV_CMDS = [
    'hook',
    'feature',
    'format',
    'lint',
    'safety',
    'typecheck',
    'commit',
    'commit-push',
    'pr',
    'changelog',
    'version',
    'review',
    'precommit',
    'stats',
    'test',
    'clean',
    'info',
    'find',
    'check',
    'setup',
]

GEN_IMAGE_FLAGS = [
    '--style',
    '--count',
    '--size',
    '--aspect',
    '--quality',
    '--seed',
    '--steps',
    '--cfg-scale',
    '--enhance',
    '--no-enhance',
    '--negative',
    '--model',
    '--from-file',
    '--describe',
    '--image',
    '--strength',
    '--compare',
    '--select',
    '--project',
    '--save',
    '--process',
    '--dry-run',
    '--list-styles',
]

GEN_VIDEO_FLAGS = [
    '--count',
    '--duration',
    '--frames',
    '--fps',
    '--size',
    '--aspect',
    '--model',
    '--project',
    '--enhance',
    '--from-file',
    '--dry-run',
]

DOMAINS = ['data', 'security', 'creative', 'film', 'research', 'documentation']
STYLES = [
    'ghibli',
    'cyberpunk',
    'watercolor',
    'ink-wash',
    'oil-painting',
    'pixel',
    'anime',
    'vintage',
    'minimal',
    'cinematic',
    'dark-fantasy',
    'steampunk',
    'ukiyo-e',
    'sketch',
]
CU_CMDS = ['status', 'screen', 'tap', 'tap-xy', 'type', 'key', 'scroll', 'wait', 'cu']
TOOL_CMDS = [
    'device',
    'location',
    'weather',
    'speak',
    'listen',
    'alarm',
    'calendar',
    'clip',
    'contacts',
    'notification',
    'photos',
    'player',
]

# ── Tab 补全器 ─────────────────────────────────────────────────


class Completer:
    def __init__(self):
        self.matches = []
        self._proj_cache = None
        self._proj_time = 0

    def _get_projects(self, text):
        now = time.time()
        if not self._proj_cache or now - self._proj_time > 30:
            pd = Path('/var/minis/workspace/omni-projects')
            self._proj_cache = sorted([p.name for p in pd.iterdir() if p.is_dir()]) if pd.exists() else []
            self._proj_time = now
        return [p for p in self._proj_cache if p.startswith(text)]

    def complete(self, text, state):
        if state == 0:
            buf = readline.get_line_buffer()
            parts = buf.split()
            self.matches = []

            # 第一级：命令
            if not parts or (len(parts) == 1 and not buf.endswith(' ')):
                self.matches = [c for c in COMMANDS if c.startswith(text)]

            # 二级补全：输入命令后按 tab
            elif len(parts) >= 1 and buf.endswith(' '):
                cmd = parts[0]
                # dev / scaffold / cu / tool / gen-image / gen-video / mcp / help 等
                if cmd == 'scaffold':
                    self.matches = [d for d in DOMAINS]
                elif cmd == 'dev':
                    self.matches = [d for d in DEV_CMDS]
                elif cmd == 'cu':
                    self.matches = [c for c in CU_CMDS]
                elif cmd == 'tool':
                    self.matches = [c for c in TOOL_CMDS]
                elif cmd in ('gen-image', 'gen-video', 'generate'):
                    flags = GEN_IMAGE_FLAGS if cmd == 'gen-image' else GEN_VIDEO_FLAGS
                    self.matches = [f for f in flags]
                elif cmd == 'mcp':
                    self.matches = ['call', 'list', '--port']
                elif cmd == 'help':
                    self.matches = ['all'] + COMMANDS
                elif cmd in ('exec', 'generate'):
                    self.matches = self._get_projects('')
                elif cmd == 'inspect':
                    self.matches = ['/var/minis/skills/cycle-agent', '/var/minis/skills', '/var/minis/workspace']

            # 二级补全：输入命令+部分字符
            elif len(parts) == 2:
                cmd = parts[0]
                prefix = parts[1]
                if cmd == 'scaffold':
                    self.matches = [d for d in DOMAINS if d.startswith(prefix)]
                elif cmd == 'dev':
                    self.matches = [d for d in DEV_CMDS if d.startswith(prefix)]
                elif cmd == 'cu':
                    self.matches = [c for c in CU_CMDS if c.startswith(prefix)]
                elif cmd == 'tool':
                    self.matches = [c for c in TOOL_CMDS if c.startswith(prefix)]
                elif cmd in ('gen-image', 'gen-video', 'generate'):
                    flags = GEN_IMAGE_FLAGS if cmd == 'gen-image' else GEN_VIDEO_FLAGS
                    self.matches = [f for f in flags if f.startswith(prefix)]
                elif cmd == 'mcp':
                    self.matches = [c for c in ['call', 'list', '--port'] if c.startswith(prefix)]
                elif cmd == 'help':
                    self.matches = [c for c in ['all'] + COMMANDS if c.startswith(prefix)]
                elif cmd in ('exec', 'generate'):
                    self.matches = self._get_projects(prefix)

            # 三级补全（标志值或更多标志）
            elif len(parts) >= 3:
                prev = parts[-2]
                prefix = parts[-1]
                cmd = parts[0]
                if prev == '--style':
                    self.matches = [s for s in STYLES if s.startswith(prefix)]
                elif prev == '--project':
                    self.matches = self._get_projects(prefix)
                elif prev == '--type':
                    self.matches = [t for t in ['python', 'web', 'generic', 'auto'] if t.startswith(prefix)]
                elif prev == '--aspect':
                    self.matches = [a for a in ['16:9', '9:16', '1:1', '4:3', '3:2', '21:9'] if a.startswith(prefix)]
                elif prev == '--quality':
                    self.matches = [q for q in ['hd', 'standard'] if q.startswith(prefix)]
                elif cmd in ('gen-image', 'gen-video', 'generate'):
                    flags = GEN_IMAGE_FLAGS if cmd == 'gen-image' else GEN_VIDEO_FLAGS
                    self.matches = [f for f in flags if f not in parts and f.startswith(prefix)]

        try:
            return self.matches[state]
        except IndexError:
            return None


# ── 命令执行 ────────────────────────────────────────────────────


def smart_print(text, max_lines=40):
    lines = text.splitlines()
    if len(lines) <= max_lines:
        print(text)
        return
    for i in range(0, len(lines), max_lines):
        for line in lines[i : i + max_lines]:
            print(line)
        if i + max_lines < len(lines):
            try:
                if input('--- 按回车继续 (q 退出) ---') == 'q':
                    print()
                    break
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
        r = subprocess.run(
            [sys.executable, str(OMNI)] + line.split(), capture_output=True, text=True, timeout=300, input=''
        )
    else:
        r = subprocess.run([sys.executable, str(OMNI), line], capture_output=True, text=True, timeout=300, input='')
    out = (r.stdout + r.stderr).strip()
    elapsed = time.time() - t0
    if out:
        clean = '\n'.join(l for l in out.splitlines() if 'proot' not in l and '__MINIS' not in l and 'talloc' not in l)
        smart_print(clean)
        sys.stdout.flush()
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
        ('🔧 开发', ['dev(21)', 'mcp', 'shell', 'help']),
        ('💬 系统', ['dashboard']),
    ]
    print('\n  Omni-Agent Shell  (23 命令 / Tab 补全 / exit 退出)')
    print(f'  {"─" * 46}')
    for title, cmds in groups:
        tags = '  '.join(f'[{c}]' if '(' in c else c for c in cmds)
        print(f'  {title:10s}  {tags}')
    print('  💬  "画一只猫" / "项目怎么样" / "体检"')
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
