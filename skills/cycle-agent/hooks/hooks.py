#!/usr/bin/env python3
"""
Omni-Agent Hook System — 事件驱动的安全和工作流守卫

基于 Claude Code Hook 架构 (PreToolUse/PostToolUse/SessionStart/Stop):
  1. hooks.json 定义钩子配置
  2. handlers/ 目录存放各事件处理脚本
  3. rules/*.md 文件定义自定义规则 (人类可读)
  4. hook engine 统一加载和执行
"""

import json
import os
import re
import sys
import time
from pathlib import Path

HOOKS_ROOT = Path(__file__).parent.resolve()
RULES_DIR = HOOKS_ROOT / 'rules'
HANDLERS_DIR = HOOKS_ROOT / 'handlers'
CONFIG_FILE = HOOKS_ROOT / 'hooks.json'
LOG_FILE = Path('/var/minis/workspace/.hook_log')
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)


# ── Rule Engine ───────────────────────────────────────────────────


def load_rules():
    """加载 rules/*.md 中的自定义规则"""
    rules = []
    if not RULES_DIR.exists():
        return rules
    for f in sorted(RULES_DIR.glob('*.md')):
        rule = parse_rule_file(f)
        if rule:
            rules.append(rule)
    return rules


def parse_rule_file(path):
    """解析 .local.md 规则文件"""
    content = path.read_text(encoding='utf-8', errors='ignore')
    rule = {
        'file': path.name,
        'description': '',
        'patterns': [],
        'action': 'warn',
        'message': '',
        'enabled': True,
    }
    for line in content.splitlines():
        line = line.strip()
        if line.startswith('# ') and not rule['description']:
            rule['description'] = line[2:].strip()
        elif line.startswith('## Description') or line.startswith('## Message'):
            continue
        elif line.startswith('## Action:'):
            action = line.split(':')[-1].strip().lower()
            if action in ('block', 'warn', 'allow'):
                rule['action'] = action
        elif line.startswith('- `') and '`' in line:
            # Pattern: - `some_pattern`
            pattern = line.split('`')[1]
            if pattern:
                rule['patterns'].append(pattern)
        elif line.startswith('> '):
            if not rule['message']:
                rule['message'] = line[2:].strip()
    return rule if rule['patterns'] or rule['description'] else None


def check_rules(text, rules):
    """用规则检查文本，返回命中列表"""
    hits = []
    for rule in rules:
        if not rule['enabled']:
            continue
        for pattern in rule['patterns']:
            try:
                if re.search(pattern, text, re.IGNORECASE):
                    hits.append(
                        {
                            'rule': rule['file'],
                            'pattern': pattern,
                            'action': rule['action'],
                            'message': rule['message'] or f'命中安全规则: {pattern}',
                            'description': rule['description'],
                        }
                    )
            except re.error:
                continue
    return hits


# ── Handlers ──────────────────────────────────────────────────────


def handle_session_start():
    """SessionStart 钩子：加载上下文和偏好"""
    rules = load_rules()
    enabled = [r for r in rules if r['enabled']]
    print(f'  📋 Hook: 已加载 {len(rules)} 个规则 ({len(enabled)} 启用)')


def handle_pretooluse():
    """PreToolUse 钩子：工具执行前安全检查"""
    rules = load_rules()
    if not rules:
        return

    # 获取将要执行的命令 (来自环境变量或 stdin)
    cmd_text = os.environ.get('OMNI_COMMAND', '')
    if not cmd_text and not sys.stdin.isatty():
        cmd_text = sys.stdin.read(2000)

    if not cmd_text:
        return

    hits = check_rules(cmd_text, rules)
    if not hits:
        return

    blocked = False
    for hit in hits:
        print(f'  ⚠️  Hook [{hit["rule"]}]: {hit["message"]}')
        if hit['action'] == 'block':
            blocked = True

    if blocked:
        print('  🚫  Hook 阻止了执行 (规则设为 block)')
        sys.exit(99)  # 特殊退出码标识被钩子阻止


def handle_user_prompt_submit():
    prompt_text = ''
    if not sys.stdin.isatty():
        prompt_text = sys.stdin.read(5000)
    if not prompt_text:
        return
    patterns = [
        (r'(?i)(sk-[a-zA-Z0-9]{20,})', 'possible API Key (sk-...)'),
        (r'(?i)(api_key|apikey)\s*[:=]\s*["\'][^"\']{8,}', 'possible API Key'),
        (r'(?i)(secret|token|password)\s*[:=]\s*["\'][^"\']{8,}', 'possible secret/token/password'),
        (r'(?i)ANGES_API_KEY|OPENAI_API_KEY|ANTHROPIC_API_KEY|VOLC_API_KEY', 'env var with API Key'),
    ]
    warnings = []
    for pattern, desc in patterns:
        if re.search(pattern, prompt_text):
            warnings.append(desc)
    if warnings:
        print('[UserPromptSubmit] WARNING: sensitive info detected:')
        for w in warnings:
            print(f'  - {w}')


def handle_posttooluse():
    """PostToolUse 钩子：记录执行结果"""
    status = os.environ.get('OMNI_EXIT_CODE', '0')
    cmd = os.environ.get('OMNI_COMMAND', '')[:100]
    elapsed = os.environ.get('OMNI_ELAPSED', '')

    with open(LOG_FILE, 'a') as f:
        f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} | exit={status} | {elapsed}s | {cmd}\n')


def handle_stop():
    """Stop 钩子：清理"""
    pass


# ── Install / Status / Management ─────────────────────────────────


def install_hook(target='dev'):
    """安装钩子到目标"""
    if target == 'precommit':
        content = '#!/bin/sh\n'
        content += '# Omni-Agent Hook: PreCommit\n'
        content += f'python3 {HANDLERS_DIR.parent}/hooks.py pretooluse\n'
        hp = Path('/var/minis/.git/hooks/pre-commit')
        hp.parent.mkdir(parents=True, exist_ok=True)
        hp.write_text(content)
        hp.chmod(0o755)
        print(f'  ✅ Hook 已安装: {hp}')
        return

    print(f'  Install hook for: {target}')


def status():
    """显示钩子状态"""
    config = {}
    if CONFIG_FILE.exists():
        config = json.loads(CONFIG_FILE.read_text())

    enabled_count = 0
    for event, hooks in config.get('hooks', {}).items():
        for h in hooks:
            h_name = h.get('name', '?')
            h_type = h.get('type', '?')
            print(f'  {event:20s} {h_name:20s} ({h_type})')
            enabled_count += 1

    rules = load_rules()
    print(f'\n  规则文件: {len(list(RULES_DIR.glob("*.md")))} 个')
    print(f'  有效规则: {len(rules)} 条')

    # Check handlers
    handlers = list(HANDLERS_DIR.glob('*.py')) if HANDLERS_DIR.exists() else []
    print(f'  处理器: {len(handlers)} 个')

    # Log stats
    if LOG_FILE.exists():
        lines = len(LOG_FILE.read_text().splitlines())
        print(f'  执行日志: {lines} 条')


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip())
        return

    cmd = sys.argv[1]

    if cmd in ('--help', '-h'):
        print(__doc__.strip())
    elif cmd == 'status':
        status()
    elif cmd == 'install':
        install_hook(sys.argv[2] if len(sys.argv) > 2 else 'dev')
    elif cmd == 'userpromptsubmit':
        handle_user_prompt_submit()
    elif cmd == 'pretooluse':
        handle_pretooluse()
    elif cmd == 'session-start':
        handle_session_start()
    elif cmd == 'posttooluse':
        handle_posttooluse()
    elif cmd == 'stop':
        handle_stop()
    else:
        print(f'未知命令: {cmd}')
        print(__doc__.strip())


if __name__ == '__main__':
    main()
