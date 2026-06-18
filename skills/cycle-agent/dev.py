#!/usr/bin/env python3
"""
Omni-Agent 项目开发工具链 — 统一管理 Minis 项目

用法:
  python3 dev.py <命令> [参数]

命令:
  format         代码格式化 (ruff)
  lint           全面检查 (编译+ruff+安全)
  safety         安全扫描 (bandit)
  stats          项目统计 (文件数/行数/技能数/磁盘)
  test           运行所有测试
  lint           检查 Python 语法 (编译)
  clean          清理临时文件和残留 git 对象
  info <路径>    显示文件/目录信息
  find <关键词>  搜索项目文件
  check          全面检查 + 建议

例:
  python3 dev.py stats
  python3 dev.py test
  python3 dev.py clean
"""

import json, subprocess, sys, os, re, shutil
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
    print(f'  主要技能:')
    for s in skills[:12]:
        name = s.name
        has_git = ' (独立仓库)' if name in git_repos else ''
        try:
            files = len(list(s.rglob('*')))
            print(f'    {name:35s} {files:4d} 个文件{has_git}')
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


def cmd_test():
    """运行 cycle-agent 测试"""
    print('🧪 运行 Omni-Agent 测试...')
    print()
    r = subprocess.run(
        [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
        cwd=str(CYCLE),
        capture_output=True,
        text=True,
        timeout=60,
    )
    print(r.stdout[-1500:] if len(r.stdout) > 1500 else r.stdout)
    if r.stderr:
        print(r.stderr[-500:])
    print(f'  退出码: {r.returncode}')


def cmd_lint():
    """Python 编译检查所有文件"""
    print('🔍 Python 编译检查...')
    print()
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
                print(f'✅ bandit: 无安全问题')
        except:
            print(f'⚠️ bandit 输出解析失败')
    else:
        print('❌ bandit 未安装, 运行: pip install bandit')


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
        print(f'  → 建议在手机上用文件管理器删除，或运行 git gc')
    else:
        print(f'  无残留 git 临时文件')

    # 检查嵌套 git 仓库
    nested = []
    for d in MINIS.glob('skills/*'):
        if is_git_repo(d):
            nested.append(d.name)
    if nested:
        print(f'\n  嵌套 git 仓库: {len(nested)} 个')
        print(f'  → 它们在独立的 .git 中占用空间')
        print(f'  → 如需释放空间，可在每个仓库内运行: git gc --aggressive')

    # 检查 backups
    backups = MINIS / 'shared' / 'backups'
    if backups.exists():
        bk_size = sum(f.stat().st_size for f in backups.glob('**/*') if f.is_file())
        if bk_size > 0:
            print(f'\n  备份文件: {bk_size // 1024 // 1024}MB (shared/backups/)')
            print(f'  → 确认不需要后可删除: rm -rf shared/backups/*')

    print(f'\n  建议下一步: dev check')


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
            print(f'  独立 git 仓库: 是')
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
        print(f'  {"✅" if ok else "❌"} 测试: {last}' if ok else f'  ❌ 测试失败')
    except:
        print(f'  ⚠️ 测试超时')

    # 5. 外部索引
    idx = CYCLE / 'external' / 'INDEX.json'
    if idx.exists():
        try:
            data = json.loads(idx.read_text())
            print(f'  ✅ external 索引: {data["total"]} 个文件')
        except:
            print(f'  ⚠️ external 索引损坏')
    else:
        print(f'  ⚠️ 无 external 索引')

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
        'stats': cmd_stats,
        'test': cmd_test,
        'lint': cmd_lint,
        'format': cmd_format,
        'safety': cmd_safety,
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
