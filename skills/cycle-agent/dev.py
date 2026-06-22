#!/usr/bin/env python3
"""
Omni-Agent 项目开发工具链 — 统一管理 Minis 项目

用法:
  python3 dev.py <命令> [参数]

命令:
  hook <子命令>    Hook 系统 (status/install/rules)
  feature [需求]   特性开发工作流 (7 阶段)
  format         代码格式化 (ruff)
  lint [--fix]    全面检查 (--fix 自动修复 ruff)
  run-loop [目标]  自循环引擎: 自动审计+修复直到通过
  safety         安全扫描 (bandit)
  typecheck      类型检查 (mypy)
  commit         智能提交 (分析变更→消息→提交)
  commit-push    提交并推送到远程
  pr             创建 Pull Request
  changelog      从 Git 历史生成 CHANGELOG.md
  version        查看版本/提交数/代码统计
  review         审查当前变更 (diff+安全)
  precommit      安装 Git pre-commit 钩子
  stats          项目统计
  test           运行所有测试
  clean          清理临时文件和残留 git 对象
  info <路径>    显示文件/目录信息
  find <关键词>  搜索项目文件
  check          全面检查 + 建议
  setup          安装推荐工具

例:
  python3 dev.py stats
  python3 dev.py test
  python3 dev.py clean
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MINIS = Path('/var/minis')
CYCLE = MINIS / 'skills' / 'cycle-agent'
IGNORE_DIRS = {
    '.git',
    'node_modules',
    '__pycache__',
    '.venv',
    'venv',
    'dist',
    'build',
    '.next',
    '.cache',
    'backups',
    '.l2s.tmp',
    '.l2s',
    'minis-backup-git',
    'minis-backup-src',
    'minis-push',
}


def is_git_repo(d):
    return (d / '.git').exists() and (d / '.git').is_dir()


def find_all(repo, pattern, max_depth=8):
    """查找匹配的文件，忽略大目录"""
    results = []
    try:
        for root, dirs, files in os.walk(repo):
            # 过滤忽略目录
            dirs[:] = [
                d
                for d in dirs
                if d not in IGNORE_DIRS
                and not d.startswith('.')
                and d not in ('minis-backup-git', 'minis-backup-src', 'minis-push')
            ]
            depth = root.replace(str(repo), '').count(os.sep)
            if depth > max_depth:
                dirs.clear()
                continue
            for f in files:
                if pattern in f:
                    fp = Path(root) / f
                    try:
                        size = fp.stat().st_size
                        results.append((str(fp.relative_to(repo)), size))
                    except:
                        continue
    except Exception:
        pass
    # 限制返回数量
    results.sort(key=lambda x: -x[1])
    return results[:60]


def cmd_stats():
    print('📊 Minis 项目统计')
    print()

    # 技能
    skills = [d for d in sorted(MINIS.glob('skills/*')) if d.is_dir()]
    git_repos = [s.name for s in skills if is_git_repo(s)]
    print(f'  技能总数:      {len(skills)}')
    print(f'  独立 git 仓库:  {len(git_repos)} 个 (占用大量磁盘)')
    print()

    # 代码统计 (跳过 .git 和超大目录)
    py_count = 0
    py_lines = 0
    sh_count = 0
    md_count = 0
    md_lines = 0
    total_size = 0
    for root, dirs, files in os.walk(MINIS):
        dirs[:] = [
            d
            for d in dirs
            if d not in IGNORE_DIRS
            and not d.startswith('.')
            and d not in ('minis-backup-git', 'minis-backup-src', 'minis-push')
        ]
        for f in files:
            fp = Path(root) / f
            try:
                sz = fp.stat().st_size
                if sz > 10_000_000:
                    continue  # 跳过超大文件
                total_size += sz
                if f.endswith('.py'):
                    py_count += 1
                elif f.endswith('.sh'):
                    sh_count += 1
                elif f.endswith('.md'):
                    md_count += 1
                    try:
                        md_lines += len(fp.read_text(encoding='utf-8', errors='ignore').splitlines())
                    except:
                        pass
            except:
                continue
    print(f'  Python:        {py_count} 个文件')
    print(f'  Shell:         {sh_count} 个文件')
    print(f'  Markdown:      {md_count} 个文件 ({md_lines} 行)')
    print(f'  总大小:        {total_size // 1024 // 1024}MB (不含 .git)')
    print()
    print('  主要技能:')
    for s in skills[:12]:
        name = s.name
        has_git = ' (独立仓库)' if name in git_repos else ''
        try:
            size = sum(f.stat().st_size for f in s.rglob('*') if f.is_file()) // 1024 // 1024
            files = len(list(s.rglob('*')))
            print(f'    {name:35s} {files:4d} 个文件 ({size}MB){has_git}')
        except:
            print(f'    {name:35s}')
    if len(skills) > 12:
        print(f'    ... 还有 {len(skills) - 12} 个')

    # 磁盘
    try:
        r = subprocess.run(['df', '-h', '/'], capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            for line in r.stdout.splitlines():
                if '/' in line and len(line) > 20:
                    parts = line.split()
                    print(f'\n  磁盘: {parts[4]} 已用 ({parts[2]}/{parts[1]})')
    except:
        pass

    # 关键目录大小
    for d in ['/var/minis/attachments', '/var/minis/workspace', '/var/minis/shared/backups']:
        dp = Path(d)
        if dp.exists():
            sz = sum(f.stat().st_size for f in dp.rglob('*') if f.is_file()) // 1024 // 1024
            print(f'  {d.split("/")[-1]:15s} {sz}MB')


def cmd_test():
    """运行 cycle-agent 测试"""
    print('🧪 运行 Omni-Agent 测试...')
    print()
    r = subprocess.run(
        [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'],
        cwd=str(CYCLE),
        capture_output=True,
        text=True,
        timeout=60,
    )
    lines = [l for l in r.stdout.splitlines() if 'proot' not in l and 'talloc' not in l and '__MINIS' not in l]
    print('\n'.join(lines[-5:]))
    print(f'  退出码: {r.returncode} (0=通过)' if r.returncode == 0 else f'  ❌ 退出码: {r.returncode}')
    if r.stderr:
        print(r.stderr[-300:])


def cmd_lint():
    """Python 编译检查所有文件。--fix 自动修复"""
    do_fix = '--fix' in sys.argv
    print('🔍 Python 编译检查...')
    print()
    if do_fix and _tool_ok('ruff'):
        r = subprocess.run(
            ['ruff', 'check', '--fix', str(CYCLE), '--quiet'], capture_output=True, text=True, timeout=30
        )
        subprocess.run(['ruff', 'format', str(CYCLE), '--quiet'], capture_output=True, text=True, timeout=30)
        print('  ✅ ruff 自动修复完成')
    errors = 0
    total = 0
    for root, dirs, files in os.walk(MINIS):
        dirs[:] = [
            d
            for d in dirs
            if d not in IGNORE_DIRS
            and not d.startswith('.')
            and d not in ('minis-backup-git', 'minis-backup-src', 'minis-push')
        ]
        for f in files:
            if not f.endswith('.py'):
                continue
            fp = Path(root) / f
            try:
                if fp.stat().st_size > 200000:
                    continue
                total += 1
                r = subprocess.run(
                    [sys.executable, '-m', 'py_compile', str(fp)], capture_output=True, text=True, timeout=10
                )
                if r.returncode != 0:
                    errors += 1
                    print(f'  ❌ {fp.relative_to(MINIS)}')
                    err_line = r.stderr.splitlines()[-1] if r.stderr else '?'
                    print(f'     {err_line[:120]}')
            except:
                pass
    if errors == 0:
        print(f'  ✅ 全部 {total} 个 Python 文件编译通过')
    else:
        print(f'  ⚠️  {errors}/{total} 个文件编译失败')


def cmd_commit():
    """智能 Git 提交"""
    r = subprocess.run(['git', 'status', '--short'], cwd=str(MINIS), capture_output=True, text=True, timeout=10)
    files = [l for l in r.stdout.splitlines() if l.strip()]
    if not files:
        print('  no changes')
        return
    print(f'  {len(files)} files changed')

    # 先尝试自动修复 ruff 问题
    if _tool_ok('ruff'):
        subprocess.run(['ruff', 'check', '--fix', str(CYCLE), '--quiet'], capture_output=True, text=True, timeout=30)

    diff_r = subprocess.run(['git', 'diff', '--stat'], cwd=str(MINIS), capture_output=True, text=True, timeout=10)
    diff_text = subprocess.run(['git', 'diff'], cwd=str(MINIS), capture_output=True, text=True, timeout=15).stdout[
        :2000
    ]

    msg = None
    if diff_text.strip():
        try:
            import json as _json
            import os
            import tempfile

            pl = _json.dumps(
                {
                    'messages': [
                        {
                            'role': 'user',
                            'content': f'Generate a git commit message (one line, <72 chars) for:\n{diff_text[:1500]}',
                        }
                    ]
                }
            )
            f = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
            f.write(pl)
            f.close()
            llm_r = subprocess.run(
                ['minis-model-use', 'run', '--model', 'deepseek-v4-flash', '--input', f.name],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if os.path.exists(f.name):
                os.unlink(f.name)
            if llm_r.returncode == 0:
                d = _json.loads(llm_r.stdout)
                msg = d.get('text', '').strip().split('\n')[0][:72]
        except:
            pass

    if not msg:
        types = ['.py' for f in files if '.py' in f]
        msg = f'update ({len(files)} files)' if not types else f'update: {len(types)} py files ({len(files)} total)'

    subprocess.run(['git', 'add', '-A'], cwd=str(MINIS), capture_output=True, text=True, timeout=15)
    cmt_r = subprocess.run(['git', 'commit', '-m', msg], cwd=str(MINIS), capture_output=True, text=True, timeout=15)
    print(f'  commit: {msg}')
    print(f'  {"OK" if cmt_r.returncode == 0 else "FAIL: " + cmt_r.stderr[:100]}')


def cmd_commit_push():
    """提交并推送到远程"""
    cmd_commit()
    remote = subprocess.run(['git', 'remote'], cwd=str(MINIS), capture_output=True, text=True, timeout=10)
    remotes = [r for r in remote.stdout.splitlines() if r.strip()]
    if not remotes:
        print('  no remote')
        return
    br = (
        subprocess.run(
            ['git', 'branch', '--show-current'], cwd=str(MINIS), capture_output=True, text=True, timeout=10
        ).stdout.strip()
        or 'master'
    )
    for rmt in remotes:
        p = subprocess.run(['git', 'push', rmt, br], cwd=str(MINIS), capture_output=True, text=True, timeout=30)
        print(f'  {"OK" if p.returncode == 0 else "FAIL"}: git push {rmt} {br}')


def cmd_pr():
    """创建 Pull Request"""
    br = subprocess.run(
        ['git', 'branch', '--show-current'], cwd=str(MINIS), capture_output=True, text=True, timeout=10
    ).stdout.strip()
    last = subprocess.run(
        ['git', 'log', '-1', '--pretty=%B'], cwd=str(MINIS), capture_output=True, text=True, timeout=10
    )
    title = last.stdout.strip().split('\n')[0][:72] if last.stdout.strip() else 'update'
    gh = subprocess.run(['which', 'gh'], capture_output=True, text=True, timeout=5)
    if gh.returncode == 0:
        r = subprocess.run(
            ['gh', 'pr', 'create', '--title', title, '--body', title],
            cwd=str(MINIS),
            capture_output=True,
            text=True,
            timeout=30,
        )
        print(f'  PR: {r.stdout.strip() if r.returncode == 0 else r.stderr[:100]}')
        return
    token = os.environ.get('GITHUB_TOKEN', '')
    if not token:
        c = subprocess.run(['git', 'config', '--get', 'github.token'], capture_output=True, text=True, timeout=5)
        token = c.stdout.strip()
    if not token:
        print(f'  need GITHUB_TOKEN or gh CLI. branch={br} title={title}')
        return
    import json as _json
    import re as _re
    import urllib.request as _ur

    url = subprocess.run(
        ['git', 'remote', 'get-url', 'origin'], cwd=str(MINIS), capture_output=True, text=True, timeout=10
    ).stdout.strip()
    m = _re.search(r'github\.com[:/](.+)/(.+?)\.git', url)
    if not m:
        print('  not a GitHub repo')
        return
    data = _json.dumps({'title': title, 'head': br, 'base': 'master', 'body': title}).encode()
    req = _ur.Request(
        f'https://api.github.com/repos/{m.group(1)}/{m.group(2)}/pulls',
        data=data,
        headers={'Authorization': f'token {token}', 'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        resp = _ur.urlopen(req, timeout=30)
        print(f'  PR #{_json.loads(resp.read()).get("number", "?")}')
    except Exception as e:
        print(f'  API fail: {e}')


def cmd_review():
    """审查当前变更"""
    r = subprocess.run(['git', 'status', '--short'], cwd=str(MINIS), capture_output=True, text=True, timeout=10)
    files = [l for l in r.stdout.splitlines() if l.strip()]
    if not files:
        print('  no changes')
        return
    print(f'  {len(files)} changed files')

    diff_text = subprocess.run(['git', 'diff'], cwd=str(MINIS), capture_output=True, text=True, timeout=15).stdout
    susp = []
    for pattern, desc in [
        (r'(?i)(api.key|secret|token|password)\s*[=:]\s*["\'][^"\']{8,}', 'secret leak'),
        (r'(?i)debug\s*=\s*True', 'debug on'),
        (r'shell=True', 'shell=True'),
    ]:
        if re.search(pattern, diff_text):
            susp.append(desc)
    if susp:
        print(f'  WARN: {", ".join(susp)}')
    else:
        print('  OK: no secrets found')


def cmd_changelog():
    """从 Git 历史生成 CHANGELOG.md"""
    print('📝 生成 CHANGELOG.md...')
    r = subprocess.run(
        ['git', 'log', '--oneline', '--no-decorate', '-100'], cwd=str(MINIS), capture_output=True, text=True, timeout=15
    )
    commits = r.stdout.splitlines()
    if not commits:
        print('  no commits')
        return

    groups = {'feat': [], 'fix': [], 'refactor': [], 'docs': [], 'toolchain': [], 'other': []}
    keywords = {
        'feat': ['新增', '添加', 'add', 'feat', 'feature', 'gen-'],
        'fix': ['修复', 'fix', '修', 'bug'],
        'refactor': ['重构', 'refactor', '清理', '优化', 'clean', 'remove', '删除', '重写'],
        'docs': ['文档', 'doc', 'readme', 'README'],
        'toolchain': ['工具链', 'toolchain', 'mcp', 'dev ', 'ci', 'test'],
    }
    for c in commits:
        msg = c.split(' ', 1)[-1] if ' ' in c else c
        cat = 'other'
        for group, kws in keywords.items():
            if any(k.lower() in msg.lower() for k in kws):
                cat = group
                break
        groups[cat].append(msg[:72])

    lines = ['# CHANGELOG', '', f'> 自动生成于 {datetime.now().strftime("%Y-%m-%d %H:%M")}', '']
    cat_names = {
        'feat': '🚀 新功能',
        'fix': '🐛 修复',
        'refactor': '🔧 重构',
        'docs': '📖 文档',
        'toolchain': '🛠️ 工具链',
        'other': '📌 其他',
    }
    for cat, name in cat_names.items():
        if groups[cat]:
            lines.append(f'## {name}')
            for m in groups[cat][:30]:
                lines.append(f'- {m}')
            lines.append('')

    lines.append(f'---\n合计 {len(commits)} 次提交\n')
    changelog = MINIS / 'CHANGELOG.md'
    changelog.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'  ✅ {changelog} ({len(commits)} commits)')


def cmd_version():
    """查看/更新版本号"""
    v_file = MINIS / 'pyproject.toml'
    if v_file.exists():
        text = v_file.read_text(encoding='utf-8')
        for line in text.splitlines():
            if 'version' in line and '=' in line:
                ver = line.split('=')[-1].strip().strip('"').strip("'")
                print(f'  📦 当前版本: {ver}')
                break

    try:
        r = subprocess.run(['git', 'log', '--oneline'], cwd=str(MINIS), capture_output=True, text=True, timeout=10)
        print(f'  📊 提交数: {len(r.stdout.splitlines())}')
    except:
        pass

    total = sum(f.stat().st_size for f in CYCLE.glob('*.py') if f.is_file())
    print(f'  📏 cycle-agent: {total // 1024}KB / {len(list(CYCLE.glob("*.py")))} 个文件')


def cmd_precommit():
    """安装 Git pre-commit 钩子"""
    hp = MINIS / '.git' / 'hooks' / 'pre-commit'
    hp.parent.mkdir(parents=True, exist_ok=True)
    content = '#!/bin/sh\n# Omni pre-commit hook\n# 只检查语法错误 (E9/F) 和密钥泄露。不检查安全规则 (S) 和风格问题\nCHANGED_PY=$(git diff --cached --name-only --diff-filter=ACM | grep "\\.py$")\nif [ -n "$CHANGED_PY" ] && command -v ruff >/dev/null 2>&1; then\n  for f in $CHANGED_PY; do\n    [ -f "$f" ] && ruff check --select=E9,F --quiet "$f" || { echo "Syntax error in $f"; exit 1; }\n  done\nfi\nif command -v mypy >/dev/null 2>&1; then\n  for f in $CHANGED_PY; do\n    [ -f "$f" ] && mypy --no-strict-optional --ignore-missing-imports "$f" 2>/dev/null || true\n  done\nfi\ngit diff --cached | grep -E "(api_key|secret|token|password)" >/dev/null 2>&1 && { echo "Secret leak detected!"; exit 1; }\necho "pre-commit ok"\n'
    hp.write_text(content, encoding='utf-8')
    hp.chmod(0o755)
    print(f'  pre-commit hook installed: {hp}')
    print('  runs: ruff + secret scan before each commit')


def cmd_hook():
    """Hook 系统管理 (status/install/create/rules)"""
    args_list = sys.argv[sys.argv.index('hook') + 1 :] if 'hook' in sys.argv else []
    sub_cmd = args_list[0] if args_list else 'status'
    hook_py = CYCLE / 'hooks' / 'hooks.py'

    if sub_cmd in ('status', 'info'):
        r = subprocess.run([sys.executable, str(hook_py), 'status'], capture_output=True, text=True, timeout=10)
        print(r.stdout)
        return

    if sub_cmd == 'install':
        target = args_list[1] if len(args_list) > 1 else 'precommit'
        r = subprocess.run(
            [sys.executable, str(hook_py), 'install', target], capture_output=True, text=True, timeout=10
        )
        print(r.stdout or r.stderr[:200])
        return

    if sub_cmd == 'rules':
        rules_dir = CYCLE / 'hooks' / 'rules'
        rules = sorted(rules_dir.glob('*.md')) if rules_dir.exists() else []
        if args_list[1:] and args_list[1] == 'create':
            name = args_list[2] if len(args_list) > 2 else 'custom-rule'
            path = rules_dir / f'{name}.local.md'
            if not path.exists():
                path.write_text(f'# {name}\n\n> 自定义规则描述\n\n## Action: warn\n\n- `pattern`\n', encoding='utf-8')
                print(f'  ✅ 规则已创建: {path}')
            else:
                print(f'  ⚠️  规则已存在: {path}')
            return
        if rules:
            print(f'  📋 Hook 规则 ({len(rules)} 个):')
            for r in rules:
                content = r.read_text(encoding='utf-8', errors='ignore')
                desc = ''
                for line in content.splitlines():
                    if line.startswith('# ') and r.name != line[2:].strip():
                        desc = line[2:].strip()[:60]
                        break
                print(f'    {r.stem:30s} {desc}')
        else:
            print('  📋 暂无规则文件')
        return

    if sub_cmd == 'create':
        name = args_list[1] if len(args_list) > 1 else 'custom-rule'
        rules_dir = CYCLE / 'hooks' / 'rules'
        rules_dir.mkdir(parents=True, exist_ok=True)
        path = rules_dir / f'{name}.local.md'
        template = f'# {name}\n\n> 自定义规则描述\n\n## Action: warn\n\n- `pattern1`\n- `pattern2`\n'
        path.write_text(template, encoding='utf-8')
        print(f'  ✅ 规则已创建: {path}')
        return

    print('  Hook 子命令: status / install / rules / create <name>')


def cmd_feature():
    """7 阶段特性开发工作流 (基于 Claude Code feature-dev)"""
    args_list = sys.argv[sys.argv.index('feature') + 1 :] if 'feature' in sys.argv else []
    requirement = ' '.join(args_list) if args_list else ''

    print('📋 特性开发工作流')
    print('')

    phases = [
        ('1. 需求理解', '明确要做什么'),
        ('2. 代码探索', '理解现有代码结构'),
        ('3. 架构设计', '设计方案和接口'),
        ('4. 实现计划', '拆解为可执行步骤'),
        ('5. 编写代码', '逐步实现'),
        ('6. 审查', '验证质量和正确性'),
        ('7. 测试', '确保可用'),
    ]

    for title, desc in phases:
        print(f'  {title:20s} {desc}')
    print()

    if not requirement:
        print('  用法: dev feature <需求描述>')
        print('  例:  dev feature "添加 gen-image --upscale 参数"')
        print()
        print('  流程说明:')
        print('  1. 先理解需求和现有代码')
        print('  2. 设计方案后再写代码')
        print('  3. 实现后审查+测试')
        return

    # Phase 1: 生成特性开发计划
    print(f'🎯 需求: {requirement}')
    print()

    # 分析变更影响
    changes = subprocess.run(
        ['git', 'diff', '--stat', 'HEAD~5'], cwd=str(MINIS), capture_output=True, text=True, timeout=10
    )

    llm_prompt = f"""You are a senior developer planning a feature implementation.

Feature: {requirement}

This is a Python project (omni-agent, 7000+ lines, CLI tool for image generation/device control/dev toolchain).
The main file is skills/cycle-agent/omni.py.

Generate a feature development plan with these sections:
1. **Requirements** - what needs to be built, edge cases, constraints
2. **Code exploration needed** - which files/functions to read
3. **Design decisions** - architecture choices, interface changes
4. **Implementation steps** - ordered, each with file and function
5. **Verification** - how to test

Keep it concise and actionable. Focus on what files to change and how."""

    print('  🤖 LLM 正在分析需求...')
    try:
        import json as _json
        import os
        import tempfile

        pl = _json.dumps({'messages': [{'role': 'user', 'content': llm_prompt}]})
        f = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        f.write(pl)
        f.close()
        r = subprocess.run(
            ['minis-model-use', 'run', '--model', 'deepseek-v4-flash', '--input', f.name],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if os.path.exists(f.name):
            os.unlink(f.name)
        if r.returncode == 0:
            d = _json.loads(r.stdout)
            plan = d.get('text', '').strip()
            if plan:
                print()
                for line in plan.splitlines():
                    if line.startswith('#'):
                        print(f'\n{line}')
                    else:
                        print(f'  {line}')
                print()
                print('  特性开发计划已生成。按 7 阶段推进:')
                for title, desc in phases:
                    print(f'    {title:20s} {desc}')
                return
    except:
        pass

    print('  LLM 分析失败，手动推进以下阶段:')
    for title, desc in phases:
        print(f'    {title:20s} {desc}')


def cmd_format():
    """代码格式化 (ruff)"""
    if not _tool_ok('ruff'):
        print('❌ ruff 未安装，运行: apk add py3-ruff 或 pip install ruff')
        return
    print('🎨 ruff format...')
    r = subprocess.run(['ruff', 'format', str(CYCLE)], capture_output=True, text=True, timeout=30)
    changed = [l for l in r.stdout.splitlines() if ' reformatted' in l or ' fixed' in l]
    print(f'  ✅ 完成 ({len(changed)} 个文件修改)' if changed else '  ✅ 无需修改')


def cmd_safety():
    """安全扫描 (bandit)"""
    if _tool_ok('bandit'):
        r = subprocess.run(
            ['bandit', '-r', str(CYCLE), '-f', 'json', '--quiet'], capture_output=True, text=True, timeout=60
        )
        try:
            data = json.loads(r.stdout)
            issues = data.get('results', [])
            if issues:
                print(f'🔒 bandit: {len(issues)} 个问题')
                for i in issues[:15]:
                    print(f'  [{i["issue_severity"]}] {i["filename"]}:{i["line_number"]} - {i["issue_text"][:80]}')
            else:
                print('✅ bandit: 无安全问题')
        except:
            print('⚠️ bandit 输出解析失败')
    else:
        print('❌ bandit 未安装, 运行: pip install bandit')


def cmd_typecheck():
    """类型检查 (mypy)"""
    if not _tool_ok('mypy'):
        print('  mypy 未安装，运行: pip install mypy')
        return
    print('🔍 mypy 类型检查...')
    files = sorted(CYCLE.glob('*.py'))
    errors = 0
    for f in files:
        r = subprocess.run(
            ['mypy', '--no-strict-optional', '--ignore-missing-imports', '--follow-imports', 'skip', str(f)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        err_lines = [l for l in (r.stdout + r.stderr).splitlines() if 'error:' in l.lower() or ' Error:' in l]
        if err_lines:
            errors += len(err_lines)
            for line in err_lines[:3]:
                print(f'  {line[:120]}')
    if errors == 0:
        print(f'  ✅ {len(files)} 个文件, 无类型错误')
    else:
        print(f'  ⚠️  {errors} 个类型错误 (不影响运行)')


def cmd_run_loop():
    """自循环引擎: 委托 loop_engine.py 自动审计+修复直到通过"""
    args_list = sys.argv[sys.argv.index('run-loop') + 1:] if 'run-loop' in sys.argv else []
    goal = ' '.join([a for a in args_list if not a.startswith('--') and not a.isdigit()])
    max_loops = 8
    verbose = False
    no_commit = False
    for i, a in enumerate(args_list):
        if a == '--max-loops' and i + 1 < len(args_list):
            try: max_loops = int(args_list[i + 1])
            except: pass
        if a == '--verbose': verbose = True
        if a == '--no-commit': no_commit = True
    if not goal:
        print('用法: dev run-loop <目标> [--max-loops N] [--verbose] [--no-commit]')
        print('例: dev run-loop "修复所有问题"')
        print('     dev run-loop "优化代码质量" --max-loops 5 --verbose')
        return
    env = os.environ.copy()
    cmd = [sys.executable, str(CYCLE / 'loop_engine.py'), goal,
           '--max-loops', str(max_loops), '--timeout', '600']
    if verbose: cmd.append('--verbose')
    if no_commit: cmd.append('--no-commit')
    r = subprocess.run(cmd, cwd=str(CYCLE), env=env, timeout=900)
    if r.returncode != 0:
        print(f'run-loop exit code: {r.returncode}')

def cmd_setup():
    """安装推荐工具"""
    for t, cmd in [('ruff', 'apk add py3-ruff'), ('bandit', 'pip install bandit')]:
        if _tool_ok(t):
            print(f'  ✅ {t} 已安装')
        else:
            print(f'  ⏳ 安装 {t}...')
            subprocess.run(cmd.split(), capture_output=True, text=True, timeout=120)
            print(f'  {"✅" if _tool_ok(t) else "⚠️"} {t} 安装{"成功" if _tool_ok(t) else "失败"}')
    print('  可用命令: format / lint / safety / check')


def _tool_ok(name):
    r = subprocess.run(['which', name], capture_output=True, text=True, timeout=5)
    return r.returncode == 0


def cmd_clean():
    """清理临时文件和残留 git 对象"""
    print('🧹 清理临时文件...')

    freed = 0
    patterns = [
        (MINIS / 'attachments', 'proc-*.png'),
        (MINIS / 'workspace', '*.html'),
    ]

    # 清理本地处理的临时图
    if (MINIS / 'attachments').exists():
        for f in (MINIS / 'attachments').glob('proc-*.png'):
            try:
                sz = f.stat().st_size
                f.unlink()
                freed += sz
            except:
                pass

    # 清理 workspace 临时 HTML
    if (MINIS / 'workspace').exists():
        for f in (MINIS / 'workspace').glob('*.html'):
            try:
                sz = f.stat().st_size
                f.unlink()
                freed += sz
            except:
                pass

    print(f'  清理临时文件: {freed // 1024}KB')

    # 检查残留 git 对象 (l2s 临时文件)
    git_tmp = 0
    git_tmp_count = 0
    for root, dirs, files in os.walk(MINIS):
        if '.git' not in root:
            continue
        for f in files:
            if f.startswith('.l2s.tmp') or '.l2s.' in f:
                fp = Path(root) / f
                try:
                    git_tmp += fp.stat().st_size
                    git_tmp_count += 1
                except:
                    pass

    if git_tmp_count > 0:
        print(f'  发现 {git_tmp_count} 个残留 git 临时文件 ({git_tmp // 1024}KB)')
        print('  → 建议在手机上用文件管理器删除，或运行 git gc')
    else:
        print('  无残留 git 临时文件')

    # 检查嵌套 git 仓库
    nested = []
    for d in MINIS.glob('skills/*'):
        if is_git_repo(d):
            nested.append(d.name)
    if nested:
        print(f'\n  嵌套 git 仓库: {len(nested)} 个')
        print('  → 它们在独立的 .git 中占用空间')
        print('  → 如需释放空间，可在每个仓库内运行: git gc --aggressive')

    # 检查 backups
    backups = MINIS / 'shared' / 'backups'
    if backups.exists():
        bk_size = sum(f.stat().st_size for f in backups.glob('**/*') if f.is_file())
        if bk_size > 0:
            print(f'\n  备份文件: {bk_size // 1024 // 1024}MB (shared/backups/)')
            print('  → 确认不需要后可删除: rm -rf shared/backups/*')

    print('\n  建议下一步: dev check')


def cmd_info(path_str):
    path = Path(path_str).resolve()
    if not path.exists():
        print(f'路径不存在: {path}')
        return
    if path.is_dir():
        files = list(path.rglob('*'))
        py = sum(1 for f in files if f.suffix == '.py')
        md = sum(1 for f in files if f.suffix == '.md')
        total = len(files)
        try:
            size = sum(f.stat().st_size for f in files if f.is_file()) // 1024 // 1024
        except:
            size = 0
        print(f'{path.name}/')
        print(f'  文件: {total} (Python: {py}, Markdown: {md})')
        print(f'  大小: {size}MB')
        if is_git_repo(path):
            print('  独立 git 仓库: 是')
    else:
        sz = path.stat().st_size
        print(f'{path.name} ({sz // 1024}KB)')


def cmd_find(keywords):
    query = ' '.join(keywords)
    print(f'🔍 搜索: "{query}"')
    print()
    results = find_all(MINIS, query)
    if not results:
        print('  未找到匹配项')
        return
    for path, size in results[:30]:
        print(f'  {path:70s} ({size // 1024}KB)' if size > 1024 else f'  {path}')
    if len(results) > 30:
        print(f'  ... 还有 {len(results) - 30} 个')


def cmd_check():
    """全面健康检查"""
    print('🔍 Minis 项目全面检查')
    print()

    # 1. 磁盘
    try:
        r = subprocess.run(['df', '-h', '/'], capture_output=True, text=True, timeout=5)
        for line in r.stdout.splitlines():
            if '/' in line and len(line) > 20:
                parts = line.split()
                pct = int(parts[4].replace('%', ''))
                print(f'  {"❌" if pct > 90 else "✅"} 磁盘: {pct}% 已用 ({parts[2]}/{parts[1]})')
    except:
        pass

    # 2. 嵌套 git
    nested = [d for d in MINIS.glob('skills/*') if is_git_repo(d)]
    print(f'  {"⚠️" if nested else "✅"} 嵌套 git 仓库: {len(nested)} 个')
    if nested:
        for d in nested:
            try:
                r = subprocess.run(['git', 'log', '--oneline'], cwd=str(d), capture_output=True, text=True, timeout=5)
                commits = len(r.stdout.splitlines()) if r.stdout.strip() else 0
                print(f'      {d.name}: {commits} 提交')
            except:
                print(f'      {d.name}')

    # 3. Python 编译
    py_errors = 0
    py_total = 0
    for root, dirs, files in os.walk(CYCLE):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for f in files:
            if not f.endswith('.py'):
                continue
            py_total += 1
            try:
                r = subprocess.run(
                    [sys.executable, '-m', 'py_compile', str(Path(root) / f)], capture_output=True, text=True, timeout=5
                )
                if r.returncode != 0:
                    py_errors += 1
            except:
                py_errors += 1
    print(f'  {"❌" if py_errors else "✅"} Python 编译: cycle-agent ({py_total} 文件, {py_errors} 错误)')

    # 4. 测试
    try:
        r = subprocess.run(
            [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'],
            cwd=str(CYCLE),
            capture_output=True,
            text=True,
            timeout=30,
        )
        last = r.stdout.splitlines()[-1] if r.stdout.strip() else '?'
        ok = r.returncode == 0
        # 过滤 proot 调试输出
        out = r.stdout + '\n' + r.stderr
        lines = [l for l in out.splitlines() if l.strip()]
        test_lines = [l for l in lines if re.search(r'\d+ tests? in', l) or l in ('OK',) or l.startswith('FAILED')]
        if not test_lines:
            test_lines = [
                l for l in reversed(lines) if len(l) < 80 and ('OK' in l or 'FAIL' in l or 'test' in l.lower())
            ]
        result = test_lines[0] if test_lines else '?'
        ok = 'OK' in result or ('FAILED' not in result and r.returncode == 0)
        print(f'  {"✅" if ok else "❌"} 测试: {result}')
    except:
        print('  ⚠️ 测试超时')

    # 5. 外部索引
    idx = CYCLE / 'external' / 'INDEX.json'
    if idx.exists():
        try:
            data = json.loads(idx.read_text())
            print(f'  ✅ external 索引: {data["total"]} 个文件')
        except:
            print('  ⚠️ external 索引损坏')
    else:
        print('  ⚠️ 无 external 索引')

    print()
    print('  建议:')
    if nested:
        print(f'  → 合并或清理 {len(nested)} 个嵌套 git 仓库以释放空间')
    print('  → 运行 dev clean 清理临时文件')
    print('  → 运行 dev test 验证核心功能')
    print('  → 运行 dev lint 检查 Python 代码')


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('--help', '-h'):
        print(__doc__.strip())
        return

    cmd = sys.argv[1]
    args = sys.argv[2:]

    handlers = {
        'run-loop': cmd_run_loop,
        'stats': cmd_stats,
        'test': cmd_test,
        'lint': cmd_lint,
        'format': cmd_format,
        'safety': cmd_safety,
        'typecheck': cmd_typecheck,
        'changelog': cmd_changelog,
        'version': cmd_version,
        'feature': cmd_feature,
        'hook': cmd_hook,
        'commit': cmd_commit,
        'commit-push': cmd_commit_push,
        'pr': cmd_pr,
        'review': cmd_review,
        'precommit': cmd_precommit,
        'clean': cmd_clean,
        'info': lambda: cmd_info(' '.join(args) if args else str(MINIS)),
        'find': lambda: cmd_find(args),
        'check': cmd_check,
    }

    fn = handlers.get(cmd)
    if fn:
        fn()
    else:
        print(f'未知命令: {cmd}')
        print(__doc__.strip())


if __name__ == '__main__':
    main()
