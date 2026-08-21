#!/usr/bin/env python3
"""
Omni-Agent CLI — 统一入口

用法:
  omni status
  omni scan
  omni search <关键词>
  omni route <用户需求>
  omni phase <1-8>
  omni dashboard
  omni run <用户需求>
  omni inspect <目录> [--type python|web|generic]
  omni domains [需求]
  omni template <能力域或需求>
  omni scaffold <domain|需求> <项目名>
  omni exec <项目目录>
  omni projects [--json|--stats]
  omni generate <项目目录> [shot|A|B|C|all]
  omni gen-image <prompt>
  omni gen-video <prompt>
  omni exsearch <关键词>
  omni cu <指令>
  omni mcp [--port 8080 | call <工具> | list]
  omni tool <工具> [参数]
  omni dev <命令> [参数]
  omni run-loop <目标>
  omni team <目标> [--rounds N]
  omni team-dashboard          - 启动团队引擎实时面板
  omni dashboard               - 生成能力总览 HTML
  omni shell
  omni help [命令]
  omni upgrade
  omni doctor
  omni config
"""

import html
import json
import os
import re
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path('/var/minis/skills/cycle-agent')
EXT = ROOT / 'external'
INDEX = EXT / 'INDEX.json'
KB = Path('/var/minis/knowledge')
DASHBOARD = KB / 'dashboard.html'
DOMAIN_INDEX = KB / 'prompts' / 'DOMAIN-INDEX.json'

PHASES = {
    1: ('诊断', ['报错', '异常', '失败', '不工作', '检查', '体检', '问题', 'root', 'cause', 'debug', 'bug']),
    2: ('设计', ['设计', '架构', '方案', '规划', '蓝图', '选型', 'design', 'architecture', 'plan']),
    3: ('编码', ['实现', '写代码', '开发', '代码', '功能', 'execute', 'implement', 'code']),
    4: ('审核', ['审核', '审查', 'review', '安全', '漏洞', '质量', '风险', 'audit']),
    5: ('验证', ['测试', '验证', '验收', '通过', '回归', 'test', 'verify', 'check']),
    6: ('调试', ['调试', '修复', '定位', 'bug', 'fix', 'debug', '崩溃']),
    7: ('优化', ['优化', '重构', '性能', '慢', '精简', 'refactor', 'performance', 'optimize']),
    8: ('知识库', ['总结', '记录', '沉淀', '压缩', '文档', '知识', 'memory', 'docs', 'learn']),
}


def sh(cmd):
    args = shlex.split(cmd) if isinstance(cmd, str) else cmd
    return subprocess.run(args, cwd=str(ROOT), text=True, capture_output=True, timeout=60)


def minis_url(path):
    """返回百分号编码的 minis:// URL，用于 Markdown 内联展示"""
    import urllib.parse

    return f'minis://attachments/{urllib.parse.quote(str(Path(path).name))}'


def load_index():
    if not INDEX.exists():
        r = sh('python3 build-index.py')
        if r.returncode != 0:
            raise SystemExit(r.stdout + r.stderr)
    return json.loads(INDEX.read_text(encoding='utf-8'))


def cmd_status_impl():
    r = sh('python3 healthcheck.py')
    print(r.stdout or r.stderr)


def cmd_scan():
    r = sh('python3 capability-scanner.py --json')
    if r.returncode == 0:
        data = json.loads(r.stdout)
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(r.stdout + r.stderr)


def cmd_search(args):
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py search <关键词>')
        print('双路搜索: 知识库 + external 参考文件。')
        print('例: search "debug bug" / search "review code"')
        return
    r = subprocess.run(
        ['python3', 'kb_retrieve.py', 'search', *args], cwd=str(ROOT), text=True, capture_output=True, timeout=60
    )
    print(r.stdout or r.stderr)


def load_domains():
    if not DOMAIN_INDEX.exists():
        return []
    try:
        return json.loads(DOMAIN_INDEX.read_text(encoding='utf-8')).get('domains', [])
    except Exception:
        return []


def detect_domain(text):
    t = text.lower()
    best = None
    for d in load_domains():
        score = sum(1 for kw in d.get('keywords', []) if kw.lower() in t)
        if score and (best is None or score > best[0]):
            best = (score, d)
    return best[1] if best else None


def cmd_domains(args):
    if args and args[0] in ('--help', '-h'):
        print('用法: omni.py domains [需求]')
        print('列出或匹配能力域模板。')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  domains                         # 列出全部')
        print('  domains "帮我分析 CSV 数据"       # 匹配')
        return

    domains = load_domains()
    if args:
        d = detect_domain(' '.join(args))
        if d:
            print(f'建议能力域: {d["name"]} ({d["id"]})')
            print(f'模板: /var/minis/knowledge/prompts/{d["template"]}')
            print('\n关键词: ' + ', '.join(d.get('keywords', [])[:12]))
        else:
            print('未匹配到已建模板能力域。当前有:')
            for x in domains:
                print(f'- {x["name"]} ({x["id"]}) → {x["template"]}')
        return
    print('已建能力域模板:')
    for d in domains:
        print(f'- {d["name"]} ({d["id"]}) → knowledge/prompts/{d["template"]}')


def cmd_template(args):
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py template <domain|需求>')
        print('打印能力域模板内容。可用: security/data/creative/film/research/documentation')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  template security')
        print('  template data')
        print('  template "帮我设计海报"')
        return
        print('用法: omni.py template <security|data|creative|需求>')
        return
    query = ' '.join(args)
    domains = load_domains()
    d = next((x for x in domains if query.lower() in {x['id'].lower(), x['name'].lower()}), None)
    if d is None:
        d = detect_domain(query)
    if d is None:
        print('未匹配到模板。可用: security / data / creative')
        return
    path = KB / 'prompts' / d['template']
    print(f'# {d["name"]}模板 — {path}\n')
    try:
        print(path.read_text(encoding='utf-8'))
    except Exception as e:
        print(f'读取失败: {e}')


def detect_phase(text):
    t = text.lower()
    domain = detect_domain(text)
    # 明确命中能力域时，优先使用该域默认阶段（如安全→审核、数据→编码/分析、创意→设计）
    if domain and domain.get('default_phase'):
        return int(domain['default_phase'])
    scores = []
    for p, (name, kws) in PHASES.items():
        score = sum(1 for kw in kws if kw.lower() in t)
        if score:
            scores.append((score, p, name))
    if scores:
        scores.sort(reverse=True)
        return scores[0][1]
    # 默认：如果是含“项目/推进/继续”，优先进入设计/规划
    if any(x in t for x in ['项目', '推进', '继续', 'project']):
        return 2
    return 1


def assets_for_phase(phase, limit=8):
    idx = load_index()
    rows = []
    for e in idx.get('entries', []):
        if phase in e.get('phases', []):
            rows.append(e)
    preferred = {
        1: ['gsd-gsd-debugger.md', 'gsd-gsd-pattern-mapper.md', 'gsd-gsd-codebase-mapper.md'],
        2: ['lattice-design-blueprint.md', 'lattice-design-first.md', 'gsd-gsd-planner.md', 'gsd-gsd-roadmapper.md'],
        3: [
            'lattice-code-forge.md',
            'gsd-gsd-executor.md',
            'gsd-gsd-code-fixer.md',
            'night-CONSTITUTION.md',
            'lattice-secure-coding.md',
        ],
        4: [
            'lattice-review.md',
            'gsd-gsd-code-reviewer.md',
            'gsd-gsd-security-auditor.md',
            'lattice-secure-coding.md',
            'ring-CLAUDE.md',
        ],
        5: ['lattice-test-quality.md', 'gsd-gsd-verifier.md', 'gsd-gsd-integration-checker.md'],
        6: ['lattice-bug-fix.md', 'gsd-gsd-debugger.md', 'gsd-gsd-debug-session-manager.md', 'gsd-gsd-code-fixer.md'],
        7: ['lattice-refactor.md', 'gsd-gsd-code-fixer.md'],
        8: ['lattice-learning-harvest.md', 'gsd-gsd-mempalace-curator.md', 'gsd-gsd-doc-synthesizer.md'],
    }.get(phase, [])
    rank = {name: i for i, name in enumerate(preferred)}
    rows.sort(key=lambda e: (rank.get(e['file'], 999), 0 if e['file'].startswith('lattice') else 1, e['size']))
    return rows[:limit]


def cmd_phase(args):
    if not args or args[0] in ('--help', '-h') or not args[0].isdigit():
        print('用法: omni.py phase <1-8>')
        print('查看某个 Phase 的所有参考资产。')
        print('阶段: 1诊断 2设计 3编码 4审核 5验证 6调试 7优化 8知识库')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  phase 4')
        return
        print('用法: omni.py phase <1-8>')
        return
    p = int(args[0])
    name = PHASES.get(p, ('未知', []))[0]
    print(f'Phase {p} — {name}')
    for e in assets_for_phase(p, 20):
        print(f'- external/{e["file"]} ({e["size"] // 1024}KB) — {e.get("summary", "")[:120]}')


def cmd_route(args):
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py route <需求>')
        print('根据用户需求自动路由到合适的 Phase 和能力域。')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  route "帮我分析 CSV 数据"')
        print('  route "审查这个项目的代码质量"')
        return
        print('用法: omni.py route <用户需求>')
        return
    text = ' '.join(args)
    p = detect_phase(text)
    name = PHASES[p][0]
    domain = detect_domain(text)
    print(f'建议阶段: Phase {p} — {name}')
    if domain:
        print(f'建议能力域: {domain["name"]} → knowledge/prompts/{domain["template"]}')
    print('')
    print('推荐读取资产:')
    for e in assets_for_phase(p, 5):
        print(f'- external/{e["file"]} — {e.get("summary", "")[:140]}')
    print('\n下一步:')
    if domain:
        print(f'1. 查看模板: python3 omni.py template {domain["id"]}')
        print(f'2. 生成计划: python3 omni.py run "{text}"')
        print('3. 需要工作区时运行 scaffold，再用 exec 推进。')
    elif p == 2:
        print('1. 明确目标/约束/验收标准\n2. 产出小步路线图\n3. 选择一个最小可交付项执行')
    elif p == 4:
        print('1. 列出审查维度\n2. 对每个问题给证据\n3. 只修可验证的问题')
    elif p == 6:
        print('1. 收集错误和复现\n2. 缩小范围\n3. 修复后加回归验证')
    else:
        print('按 cycle-agent 的 8 阶段 gate 执行，避免跳步。')


def domain_run_sections(domain_id):
    """返回能力域专用 checklist / outputs / validation"""
    sections = {
        'security': {
            'checks': [
                '确认审计边界和授权范围',
                '扫描敏感信息/硬编码密钥',
                '检查认证与授权路径',
                '检查输入处理：注入/XSS/路径穿越/SSRF',
                '检查配置安全和依赖风险',
                '每个问题必须给证据和验证方式',
            ],
            'outputs': ['安全审计报告 markdown', 'P0/P1/P2 风险清单', '修复建议与验证步骤'],
            'validation': [
                'P0 必须可复现或有明确代码证据',
                '不做破坏性测试，除非用户明确授权',
                '修复建议能被 grep/test/配置检查验证',
            ],
        },
        'data': {
            'checks': [
                '读取数据文件并识别编码/分隔符',
                '统计行列、字段类型、缺失值、重复值',
                '明确业务问题和目标指标',
                '执行分组/趋势/分布/相关性分析',
                '用 matplotlib Agg 生成图表到 /var/minis/attachments/',
                '输出结论并说明局限',
            ],
            'outputs': [
                '数据概况表',
                '关键发现 3-5 条',
                '图表 PNG（内联展示）',
                '分析脚本或 notebook 风格 Python 脚本',
                'markdown 报告',
            ],
            'validation': ['脚本可重复运行', '图表文件存在且可打开', '结论能对应到具体统计结果', '不把相关性说成因果'],
        },
        'creative': {
            'checks': [
                '明确用途、受众、尺寸、风格和禁忌',
                '给出 3 个创意方向',
                '为选中方向写生图 prompt',
                '如生成图片，下载到 /var/minis/attachments/',
                '根据反馈一次只改 1-2 个变量',
            ],
            'outputs': ['3 个创意方向', '最终 prompt', '生成图/设计说明', '迭代建议'],
            'validation': [
                '设计方向符合用途和受众',
                '尺寸/平台匹配',
                '图片已内联展示而非只给 URL',
                '复杂中文文字建议后期排版',
            ],
        },
        'film': {
            'checks': [
                '明确平台、时长、受众和情绪',
                '写核心一句话和钩子',
                '设计三段式结构',
                '产出分镜表',
                '为关键镜头写视频/生图 prompt',
                '给剪辑节奏和声音建议',
            ],
            'outputs': ['核心创意', '故事结构', '分镜表', '镜头级 prompt', '剪辑方案'],
            'validation': ['0-3 秒有钩子', '每个镜头动作单一', '时长合计合理', '中文文字不强依赖模型直接生成'],
        },
        'research': {
            'checks': [
                '明确研究问题和决策场景',
                '区分一手/二手/社区/营销资料',
                '提取每个来源的结论、证据、时间和局限',
                '构建对比矩阵',
                '分清事实/判断/建议/不确定性',
            ],
            'outputs': ['TL;DR', '来源清单', '关键发现', '对比矩阵', '建议与风险'],
            'validation': ['每个关键结论有来源或证据', '旧资料标注时间', '冲突信息明确指出', '建议服务用户决策'],
        },
        'documentation': {
            'checks': [
                '确认读者类型',
                '确认文档目标和适用范围',
                '梳理真实命令/入口/API',
                '写快速开始和示例',
                '补充故障排查、验证和回滚',
                '检查文档与代码一致性',
            ],
            'outputs': ['README/API/Runbook/CHANGELOG 等目标文档', '可复制命令', 'FAQ 或故障排查'],
            'validation': ['新用户能按文档跑通', '危险操作有验证和回滚', '命令路径真实存在', '不写空泛废话'],
        },
    }
    return sections.get(domain_id)


def make_run_plan(text):
    p = detect_phase(text)
    name = PHASES[p][0]
    assets = assets_for_phase(p, 2)
    domain = detect_domain(text)
    domain_sections = domain_run_sections(domain['id']) if domain else None
    checks = {
        1: ['收集现象/错误/日志', '列出最近变更', '给出根因假设和证据', '标注 P0/P1/P2'],
        2: ['明确目标和非目标', '列出约束和风险', '定义验收标准', '拆成最小可交付步骤'],
        3: ['确认设计输入', '小步实现', '保留回滚点', '运行最小验证'],
        4: ['架构/逻辑/安全/测试/性能分维度审查', '每个问题给证据', '不接受无证据建议', '输出修复优先级'],
        5: ['列出验收标准', '运行自动/手动验证', '记录失败项', '给出回归用例'],
        6: ['复现问题', '缩小范围', '一次只改一个变量', '修复后加回归验证'],
        7: ['找瓶颈证据', '先度量再优化', '保持行为不变', '比较优化前后'],
        8: ['提取可复用知识', '写入 memory 或 knowledge', '去重索引', '记录下一步'],
    }[p]
    if domain_sections:
        checks = domain_sections['checks']
    lines = []
    lines.append('# Omni Run Plan')
    lines.append('')
    lines.append(f'需求: {text}')
    lines.append(f'阶段: Phase {p} — {name}')
    if domain:
        lines.append(f'能力域: {domain["name"]} — `knowledge/prompts/{domain["template"]}`')
    lines.append('')
    if domain:
        lines.append('## 能力域模板')
        lines.append(f'- 路径: `/var/minis/knowledge/prompts/{domain["template"]}`')
        lines.append(f'- 可查看: `python3 /var/minis/skills/cycle-agent/omni.py template {domain["id"]}`')
        lines.append('')
    lines.append('## 推荐参考资产（最多 2 个）')
    for a in assets:
        lines.append(f'- `external/{a["file"]}` — {a.get("summary", "")[:180]}')
    lines.append('')
    lines.append('## 执行检查清单')
    for c in checks:
        lines.append(f'- [ ] {c}')
    if domain_sections:
        lines.append('')
        lines.append('## 预期产物')
        for o in domain_sections['outputs']:
            lines.append(f'- {o}')
        lines.append('')
        lines.append('## 验证标准')
        for v in domain_sections['validation']:
            lines.append(f'- [ ] {v}')
    lines.append('')
    lines.append('## 建议输出位置')
    if domain and domain['id'] in {'data', 'creative', 'film'}:
        lines.append('- 媒体/图表: `/var/minis/attachments/`，聊天中用 `![描述](minis://attachments/文件名)` 展示')
    lines.append('- 计划/报告: `/var/minis/workspace/omni-runs/` 或用户指定目录')
    lines.append('- 可复用知识: `/var/minis/knowledge/` 或 daily memory')
    lines.append('')
    lines.append('## 下一步动作')
    if domain_sections:
        lines += [
            '1. 先读取能力域模板确认输出格式。',
            '2. 按上方 checklist 执行，不跳步。',
            '3. 产物完成后按验证标准逐条检查。',
        ]
    elif p == 2:
        lines += [
            '1. 写一页设计草案：目标 / 非目标 / 约束 / 验收。',
            '2. 选一个最小可交付项，不要一次填满所有能力域。',
            '3. 完成后进入 Phase 3 实现或 Phase 4 审核。',
        ]
    elif p == 4:
        lines += ['1. 读取目标代码/文档。', '2. 按维度输出有证据的问题。', '3. 对建议逐条验证后再修。']
    elif p == 6:
        lines += ['1. 获取完整错误和复现步骤。', '2. 建立最小复现。', '3. 修复并写回归验证。']
    else:
        lines += ['1. 读取推荐资产。', '2. 按检查清单推进。', '3. 结束时沉淀到 memory/knowledge。']
    return '\n'.join(lines)


def cmd_run(args):
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py run <需求>')
        print('生成能力域专用执行计划，保存到 workspace/omni-runs/')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  run "帮我分析 CSV 数据并画图"')
        print('  run "审计这个项目有没有安全漏洞"')
        return
        print('用法: omni.py run <用户需求>')
        return
    text = ' '.join(args)
    plan = make_run_plan(text)
    out_dir = Path('/var/minis/workspace/omni-runs')
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', text)[:40].strip('-') or 'run'
    path = out_dir / f'{datetime.now().strftime("%Y%m%d-%H%M%S")}-{slug}.md'
    path.write_text(plan, encoding='utf-8')
    print(plan)
    print(f'\n✅ 已写入: {path}')


IGNORE_DIRS = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build', '.next', '.cache', 'backups'}
INSPECT_IGNORE_DIRS = IGNORE_DIRS | {'external'}  # external 是参考库，不算被审项目代码
TEXT_EXTS = {
    '.py',
    '.js',
    '.ts',
    '.tsx',
    '.jsx',
    '.json',
    '.md',
    '.txt',
    '.yml',
    '.yaml',
    '.toml',
    '.ini',
    '.cfg',
    '.html',
    '.css',
    '.sh',
    '.xml',
    '.csv',
    '.sql',
    '.go',
    '.rs',
    '.java',
    '.kt',
    '.swift',
    '.c',
    '.cpp',
    '.h',
}
DEP_FILES = {
    'requirements.txt',
    'pyproject.toml',
    'package.json',
    'pnpm-lock.yaml',
    'yarn.lock',
    'package-lock.json',
    'go.mod',
    'Cargo.toml',
    'pom.xml',
    'build.gradle',
    'Dockerfile',
    'docker-compose.yml',
}


def safe_project_path(raw):
    path = Path(raw).expanduser().resolve()
    allowed_roots = [Path('/var/minis').resolve()]
    mounts = Path('/var/minis/mounts')
    if mounts.exists():
        allowed_roots += [x.resolve() for x in mounts.iterdir() if x.is_dir()]
    if not any(path == root or root in path.parents for root in allowed_roots):
        raise SystemExit(f'拒绝扫描 {path}\n只允许扫描 /var/minis 或 /var/minis/mounts 下的用户挂载目录。')
    if not path.exists() or not path.is_dir():
        raise SystemExit(f'目录不存在或不是目录: {path}')
    return path


def walk_project(root, max_files=600):
    files = []
    skipped = 0
    for cur, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in INSPECT_IGNORE_DIRS and not d.startswith('.')]
        for name in names:
            fp = Path(cur) / name
            try:
                rel = fp.relative_to(root)
                if len(files) >= max_files:
                    skipped += 1
                    continue
                if fp.stat().st_size > 512_000:
                    skipped += 1
                    continue
                files.append(rel)
            except Exception:
                skipped += 1
    return files, skipped


def classify_project(root, files, explicit=None):
    if explicit and explicit != 'auto':
        return explicit
    names = {f.name for f in files}
    suffixes = [f.suffix.lower() for f in files]
    if 'package.json' in names or any(x in suffixes for x in ['.tsx', '.jsx', '.ts', '.js']):
        if any(x in names for x in ['vite.config.ts', 'vite.config.js', 'next.config.js', 'next.config.mjs']) or any(
            str(f).endswith(('.tsx', '.jsx')) for f in files
        ):
            return 'web'
    if 'pyproject.toml' in names or 'requirements.txt' in names or suffixes.count('.py') >= 2:
        return 'python'
    return 'generic'


def read_small(root, rel, limit=12000):
    fp = root / rel
    if rel.suffix.lower() not in TEXT_EXTS and rel.name not in DEP_FILES:
        return ''
    try:
        return fp.read_text(encoding='utf-8', errors='ignore')[:limit]
    except Exception:
        return ''


def inspect_project(root, ptype='auto'):
    files, skipped = walk_project(root)
    kind = classify_project(root, files, ptype)
    names = {f.name for f in files}
    suffix_count = {}
    for f in files:
        suffix_count[f.suffix.lower() or '[none]'] = suffix_count.get(f.suffix.lower() or '[none]', 0) + 1
    deps = [str(f) for f in files if f.name in DEP_FILES]
    tests = [
        str(f)
        for f in files
        if re.search(r'(^|/)(test|tests|spec|__tests__)(/|$)', str(f), re.I)
        or re.search(r'(test|spec)\.', f.name, re.I)
    ]
    docs = [str(f) for f in files if f.suffix.lower() == '.md']
    entries = []
    for candidate in [
        'main.py',
        'app.py',
        'server.py',
        'index.js',
        'index.ts',
        'src/main.ts',
        'src/main.tsx',
        'src/App.tsx',
        'package.json',
        'pyproject.toml',
        'SKILL.md',
        'README.md',
    ]:
        if any(str(f) == candidate for f in files):
            entries.append(candidate)
    issues = []
    if not any(f.name.lower() == 'readme.md' for f in files):
        issues.append(('P2', '缺 README.md', '项目缺少入口说明，接手成本高。'))
    if kind == 'python' and not any(f.name in {'requirements.txt', 'pyproject.toml'} for f in files):
        third_party_imports = []
        stdlib_common = set(getattr(sys, 'stdlib_module_names', set())) | {
            'os',
            'sys',
            'json',
            're',
            'subprocess',
            'pathlib',
            'datetime',
            'html',
            'math',
            'time',
            'typing',
            'collections',
            'itertools',
            'importlib',
            'tempfile',
            'unittest',
        }
        local_modules = {x.stem for x in files if x.suffix == '.py'}
        for rel in [x for x in files if x.suffix == '.py'][:80]:
            text = read_small(root, rel, 8000)
            for m in re.findall(r'^(?:import|from)\s+([A-Za-z_][A-Za-z0-9_]*)', text, re.M):
                if m not in stdlib_common and m not in local_modules:
                    third_party_imports.append(m)
        if third_party_imports:
            issues.append(
                (
                    'P1',
                    'Python 依赖声明缺失',
                    '检测到可能的第三方 import 但没有 requirements.txt/pyproject.toml: '
                    + ', '.join(sorted(set(third_party_imports))[:10]),
                )
            )
    if kind == 'web' and 'package.json' not in names:
        issues.append(('P1', 'Web 依赖声明缺失', '检测到 JS/TS/Web 文件但没有 package.json。'))
    if not tests:
        issues.append(('P2', '未发现测试目录/测试文件', '没有 tests/spec/__tests__ 或 *.test.* 文件。'))
    if len(files) >= 500:
        issues.append(('P2', '项目文件较多', '审查已限制文件数，建议聚焦 src/ 或指定子目录。'))
    # 内容级轻量检查
    todo_hits = []
    secret_hits = []
    large_py_no_main = []
    for rel in files[:300]:
        text = read_small(root, rel, 6000)
        if not text:
            continue
        if re.search(r'\b(TODO|FIXME|HACK)\b', text):
            todo_hits.append(str(rel))
        if re.search(r'(api[_-]?key|secret|token|password)\s*[:=]\s*["\'][^"\']{8,}', text, re.I):
            secret_hits.append(str(rel))
        if rel.suffix == '.py' and len(text) > 5000 and 'if __name__' not in text and rel.name in {'main.py', 'app.py'}:
            large_py_no_main.append(str(rel))
    if secret_hits:
        issues.append(('P0', '疑似硬编码密钥/密码', '命中文件: ' + ', '.join(secret_hits[:5])))
    if todo_hits:
        issues.append(('P3', '存在 TODO/FIXME/HACK', '命中文件: ' + ', '.join(todo_hits[:8])))
    if large_py_no_main:
        issues.append(('P2', '入口 Python 文件较大且无 main guard', '命中文件: ' + ', '.join(large_py_no_main[:5])))
    # 推荐 phase 4 资产
    assets = assets_for_phase(4, 3)
    lines = []
    lines.append('# Omni Inspect Report')
    lines.append('')
    lines.append(f'- 目录: `{root}`')
    lines.append(f'- 类型: `{kind}`')
    lines.append(f'- 生成: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    lines.append(f'- 文件数: {len(files)}（跳过 {skipped}）')
    lines.append('')
    lines.append('## 结构概览')
    top = sorted(suffix_count.items(), key=lambda x: x[1], reverse=True)[:12]
    lines.append('- 文件类型: ' + ', '.join(f'{k}:{v}' for k, v in top))
    lines.append('- 依赖文件: ' + (', '.join(deps[:20]) if deps else '未发现'))
    lines.append('- 测试文件/目录: ' + (', '.join(tests[:20]) if tests else '未发现'))
    lines.append('- 文档文件: ' + (', '.join(docs[:12]) if docs else '未发现'))
    lines.append('- 可能入口: ' + (', '.join(entries) if entries else '未识别'))
    lines.append('')
    lines.append('## 推荐审查资产')
    for a in assets:
        lines.append(f'- `external/{a["file"]}` — {a.get("summary", "")[:160]}')
    lines.append('')
    lines.append('## 发现问题')
    if issues:
        order = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}
        for sev, title, detail in sorted(issues, key=lambda x: order.get(x[0], 9)):
            lines.append(f'### [{sev}] {title}')
            lines.append(f'- 证据: {detail}')
            lines.append('- 建议: 先确认是否真实影响，再决定修复。')
            lines.append('')
    else:
        lines.append('未发现明显结构性问题。')
    lines.append('## 建议下一步')
    if any(x[0] == 'P0' for x in issues):
        lines.append('1. 先处理 P0，尤其是疑似密钥。')
    lines.append('1. 若要深入审查，进入 Phase 4：读取上述审查资产后按架构/逻辑/安全/测试/性能分维度检查。')
    lines.append('2. 若要修复，先从 P1 开始，小步提交。')
    lines.append('3. 修复后进入 Phase 5 验证。')
    return '\n'.join(lines)


def render_inspect_html(markdown_text, title='Omni Inspect Report'):
    import html as _html

    body = []
    in_code = False
    for line in markdown_text.splitlines():
        if line.startswith('```'):
            body.append('<pre><code>' if not in_code else '</code></pre>')
            in_code = not in_code
            continue
        if in_code:
            body.append(_html.escape(line))
            continue
        esc = _html.escape(line)
        if line.startswith('# '):
            body.append('<h1>' + esc[2:] + '</h1>')
        elif line.startswith('## '):
            body.append('<h2>' + esc[3:] + '</h2>')
        elif line.startswith('### '):
            cls = 'issue'
            if '[P0]' in line:
                cls = 'p0'
            elif '[P1]' in line:
                cls = 'p1'
            elif '[P2]' in line:
                cls = 'p2'
            elif '[P3]' in line:
                cls = 'p3'
            body.append('<h3 class="' + cls + '">' + esc[4:] + '</h3>')
        elif line.startswith('- '):
            body.append('<div class="li">• ' + esc[2:] + '</div>')
        elif line.strip() == '':
            body.append('<br>')
        else:
            body.append('<p>' + esc + '</p>')
    css = """
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#0b0d12;color:#d6deff;margin:0;padding:18px;line-height:1.55;max-width:900px}
h1{font-size:26px;color:#fff} h2{font-size:19px;color:#9db2ff;border-bottom:1px solid #26304a;padding-bottom:6px;margin-top:28px} h3{padding:10px;border-radius:8px;background:#172033}
.p0{border-left:5px solid #ff4d4d}.p1{border-left:5px solid #ff9f40}.p2{border-left:5px solid #ffd24d}.p3{border-left:5px solid #6aa7ff}
.li{margin:6px 0;padding:6px 10px;background:#111827;border-radius:6px} code,pre{background:#111827;color:#c7e6ff;border-radius:8px;padding:10px;overflow:auto} p{color:#cbd5e1}
"""
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'
        + _html.escape(title)
        + '</title><style>'
        + css
        + '</style></head><body>'
        + ''.join(body)
        + '</body></html>'
    )


def cmd_inspect(args):
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py inspect <目录> [--type python|web|generic|auto]')
        print('审查项目目录结构、识别问题、给出修复建议。自动生成 Markdown + HTML 报告。')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  inspect /var/minis/skills/cycle-agent')
        print('  inspect /var/minis/skills/cycle-agent --type python')
        return
    raw = args[0]
    ptype = 'auto'
    if '--type' in args:
        i = args.index('--type')
        if i + 1 < len(args):
            ptype = args[i + 1]
    root = safe_project_path(raw)
    report = inspect_project(root, ptype)
    out_dir = Path('/var/minis/workspace/omni-inspections')
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', root.name)[:50] or 'project'
    out = out_dir / f'{datetime.now().strftime("%Y%m%d-%H%M%S")}-{slug}.md'
    out.write_text(report, encoding='utf-8')
    html_out = out.with_suffix('.html')
    html_out.write_text(render_inspect_html(report, root.name), encoding='utf-8')
    print(report)
    print(f'\n✅ 已写入: {out}')
    print(f'🌐 HTML: {html_out}')


def slugify_name(text):
    slug = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', text).strip('-')
    slug = re.sub(r'-+', '-', slug)
    return slug[:60] or 'omni-project'


def scaffold_files(domain_id, title):
    """返回 {relative_path: content}，用于创建能力域项目骨架"""
    base_plan = make_run_plan(title)
    domain_name_map = {
        'security': '安全审计',
        'data': '数据分析',
        'creative': '创意设计',
        'film': '影视创作',
        'research': '研究调研',
        'documentation': '文档生成',
    }
    common = {
        'plan.md': base_plan + '\n',
        'README.md': f'# {title}\n\n由 Omni-Agent scaffold 创建。能力域: {domain_name_map.get(domain_id, domain_id)}。\n\n## 使用\n1. 查看 `plan.md`\n2. 按能力域模板执行\n3. 产物放到 `outputs/` 或 `/var/minis/attachments/`\n\n## 下一步\n- 先填写 `brief.md` / `scope.md` / `checklist.md` / `sources.md` 等输入文件\n- 运行 `python3 /var/minis/skills/cycle-agent/omni.py exec .`\n- 查看 `outputs/execution.md` 了解执行状态\n',
        'outputs/.gitkeep': '',
    }
    if domain_id == 'data':
        common.update(
            {
                'data/.gitkeep': '',
                'analyze.py': (ROOT / 'templates' / 'analyze_data.py').read_text(encoding='utf-8')
                if (ROOT / 'templates' / 'analyze_data.py').exists()
                else '# missing templates/analyze_data.py\n',
                'report.md': '# 数据分析报告\n\n## 数据概况\n\n## 关键发现\n\n## 图表\n\n## 结论与建议\n\n## 限制\n',
            }
        )
    elif domain_id == 'security':
        common.update(
            {
                'audit.md': '# 安全审计报告\n\n## 摘要\n\n## 发现问题\n\n### [P0/P1/P2] 标题\n- 位置:\n- 证据:\n- 影响:\n- 修复建议:\n- 验证方式:\n\n## 修复优先级\n',
                'scope.md': '# 审计边界\n\n- 审计对象:\n- 授权范围:\n- 不做事项:\n- 运行环境:\n',
            }
        )
    elif domain_id == 'creative':
        common.update(
            {
                'brief.md': """# 创意设计 Brief

> 填写以下各项，exec 后会生成 3 个方向的生图 prompt。
> 至少填 用途、受众、尺寸、风格 四项。

- 用途: 
- 受众: 
- 尺寸/平台: 
- 风格: 
- 文案: 
- 禁忌: 
""",
                'prompts.md': '# 生图 Prompts\n> 执行 omni.py exec . 后自动生成 3 个方向的 prompt。\n',
            }
        )
    elif domain_id == 'film':
        common.update(
            {
                'brief.md': """# 影视 Brief

> 填写以下各项，exec 后自动生成 7 镜分镜 + prompts。
> 至少填 平台/时长、受众、情绪 三项。

- 平台/时长: 
- 受众: 
- 情绪: 
- 核心一句话: 
""",
                'storyboard.md': '# 分镜表\n> 执行 omni.py exec . 后自动生成。\n\n| 镜号 | 时长 | 景别 | 画面 | 动作 | 镜头运动 | 台词/旁白 | 声音 |\n|---|---:|---|---|---|---|---|---|\n',
                'prompts.md': '# 镜头生成 Prompts\n> 执行 omni.py exec . 后自动生成 7 镜 prompt。\n',
            }
        )
    elif domain_id == 'research':
        common.update(
            {
                'sources.md': '# 来源记录\n\n| 来源 | 类型 | 日期 | 结论 | 可信度 | 备注 |\n|---|---|---|---|---|---|\n',
                'matrix.md': '# 对比矩阵\n\n| 选项 | 优点 | 缺点 | 成本 | 风险 | 适用场景 | 结论 |\n|---|---|---|---|---|---|---|\n',
                'report.md': '# 研究报告\n\n## TL;DR\n\n## 研究问题\n\n## 关键发现\n\n## 建议\n',
            }
        )
    elif domain_id == 'documentation':
        common.update(
            {
                'draft.md': '# 文档草稿\n\n## 摘要\n\n## 快速开始\n\n## 示例\n\n## 常见问题\n',
                'checklist.md': '# 文档检查清单\n\n- [ ] 读者明确\n- [ ] 命令可复制\n- [ ] 示例真实\n- [ ] 危险操作有验证和回滚\n',
            }
        )
    else:
        common.update({'notes.md': '# Notes\n'})
    return common


def cmd_scaffold(args):
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py scaffold <domain|需求> <项目名>')
        print('创建能力域工作区。支持 6 个能力域:')
        print('  data / security / creative / film / research / documentation')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  scaffold data 销售数据分析')
        print('  scaffold film "30秒短视频"')
        return
        print('用法: omni.py scaffold <domain|需求> <项目名>')
        print('例: omni.py scaffold data 销售数据分析')
        return
    domains = load_domains()
    first = args[0]
    d = next((x for x in domains if first.lower() in {x['id'].lower(), x['name'].lower()}), None)
    if d:
        title = ' '.join(args[1:]).strip() or d['name'] + '项目'
    else:
        title = ' '.join(args).strip()
        d = detect_domain(title)
    if d is None:
        print('未匹配能力域。可用: security/data/creative/film/research/documentation')
        return
    root = Path('/var/minis/workspace/omni-projects') / slugify_name(title)
    root.mkdir(parents=True, exist_ok=True)
    files = scaffold_files(d['id'], title)
    created = []
    for rel, content in files.items():
        fp = root / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        if fp.exists():
            continue
        fp.write_text(content, encoding='utf-8')
        created.append(rel)
    print(f'✅ 已创建项目: {root}')
    print(f'能力域: {d["name"]} ({d["id"]})')
    print('文件:')
    for rel in sorted(files):
        mark = 'new' if rel in created else 'exists'
        print(f'- {rel} [{mark}]')
    print(f'\n下一步: 查看 {root / "plan.md"}')


def detect_scaffold_domain(root):
    names = {x.name for x in root.iterdir()} if root.exists() else set()
    if 'analyze.py' in names and 'data' in names:
        return 'data'
    if {'scope.md', 'audit.md'} & names:
        return 'security'
    if 'storyboard.md' in names:
        return 'film'
    if {'sources.md', 'matrix.md'} & names:
        return 'research'
    if {'draft.md', 'checklist.md'} & names:
        return 'documentation'
    if {'brief.md', 'prompts.md'} <= names:
        return 'creative'
    plan = root / 'plan.md'
    if plan.exists():
        text = plan.read_text(encoding='utf-8', errors='ignore')[:2000]
        for d in load_domains():
            if d['name'] in text or d['id'] in text or d['template'] in text:
                return d['id']
    return 'generic'


SECURITY_PATTERNS = [
    ('P0', '疑似硬编码密钥/密码', r'(?i)(api[_-]?key|secret|token|password|passwd)\s*[:=]\s*["\'][^"\']{8,}["\']'),
    ('P1', 'subprocess shell=True', r'subprocess\.(run|Popen|call|check_output)\([^\n]*shell\s*=\s*True'),
    ('P1', '危险 eval/exec', r'\b(eval|exec)\s*\('),
    ('P1', '不安全反序列化 pickle', r'pickle\.(loads|load)\s*\('),
    ('P1', 'YAML load 未指定 SafeLoader', r'yaml\.load\s*\('),
    ('P1', 'TLS 校验关闭 verify=False', r'verify\s*=\s*False'),
    ('P2', 'Debug 模式开启', r'(?i)(debug\s*=\s*True|DEBUG\s*=\s*True|debug:\s*true)'),
    (
        'P2',
        'CORS 允许任意来源',
        r'(?i)(allow_origins\s*=\s*\[[^\]]*["\']\*["\']|Access-Control-Allow-Origin\s*[:=]\s*["\']\*)',
    ),
]


def parse_security_scope(scope_path):
    if not scope_path.exists():
        return None
    text = scope_path.read_text(encoding='utf-8', errors='ignore')
    for line in text.splitlines():
        if any(k in line.lower() for k in ['审计对象', 'target', 'path', '目录']):
            parts = re.split(r'[:：]', line, maxsplit=1)
            if len(parts) == 2:
                value = parts[1].strip().strip('`').strip()
                if value:
                    return value
    # fallback：第一条看起来像 /var/minis 路径的内容
    m = re.search(r'(/var/minis/[^\s`]+)', text)
    return m.group(1) if m else None


def is_security_pattern_definition(text, pos):
    """避免把 SECURITY_PATTERNS 规则表自身扫成漏洞。"""
    line_start = text.rfind('\n', 0, pos) + 1
    line_end = text.find('\n', pos)
    if line_end < 0:
        line_end = len(text)
    line = text[line_start:line_end]
    stripped = line.lstrip()
    # 规则表中的 tuple 行形如: ('P1', '标题', r'pattern')
    if stripped.startswith("('") and (", r'" in stripped or ', r"' in stripped):
        return True
    before = text[max(0, line_start - 2000) : line_start]
    if 'SECURITY_PATTERNS' in before and stripped.startswith('('):
        return True
    return False


def scan_security_target(target):
    target = safe_project_path(str(target))
    files, skipped = walk_project(target, max_files=800)
    findings = []
    for rel in files:
        if rel.suffix.lower() not in TEXT_EXTS and rel.name not in DEP_FILES:
            continue
        text = read_small(target, rel, 30000)
        if not text:
            continue
        for sev, title, pattern in SECURITY_PATTERNS:
            # 代码类规则不扫描文档和测试文件，避免误报
            code_only = (
                'shell=True' in title
                or '危险' in title
                or 'pickle' in title
                or 'YAML' in title
                or 'TLS 校验' in title
                or 'Debug' in title
                or 'CORS' in title
            )
            if code_only and (
                rel.suffix in {'.md', '.rst', '.txt', '.html', '.css', '.json'} or 'test_' in str(rel).lower()
            ):
                continue
            for m in re.finditer(pattern, text):
                if is_security_pattern_definition(text, m.start()):
                    continue
                line_no = text.count('\n', 0, m.start()) + 1
                snippet = text[max(0, m.start() - 80) : m.end() + 80].replace('\n', ' ')
                findings.append(
                    {
                        'severity': sev,
                        'title': title,
                        'file': str(rel),
                        'line': line_no,
                        'evidence': snippet[:240],
                    }
                )
    order = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}
    findings.sort(key=lambda x: (order.get(x['severity'], 9), x['file'], x['line']))
    return target, files, skipped, findings


def write_security_audit(project_root, target, files, skipped, findings):
    outputs = project_root / 'outputs'
    outputs.mkdir(exist_ok=True)
    json_path = outputs / 'security-findings.json'
    json_path.write_text(
        json.dumps(
            {
                'target': str(target),
                'scanned_files': len(files),
                'skipped': skipped,
                'findings': findings,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding='utf-8',
    )
    counts = {}
    for f in findings:
        counts[f['severity']] = counts.get(f['severity'], 0) + 1
    lines = [
        '# 安全审计报告',
        '',
        f'- 审计对象: `{target}`',
        f'- 扫描文件: {len(files)}（跳过 {skipped}）',
        f'- 风险计数: P0={counts.get("P0", 0)}, P1={counts.get("P1", 0)}, P2={counts.get("P2", 0)}',
        '',
        '## 发现问题',
    ]
    if not findings:
        lines.append('未发现基础规则命中的明显问题。')
    else:
        for f in findings:
            lines += [
                f'### [{f["severity"]}] {f["title"]}',
                f'- 位置: `{f["file"]}:{f["line"]}`',
                f'- 证据: `{f["evidence"]}`',
                '- 影响: 需要人工确认是否可被利用。',
                '- 修复建议: 移除敏感信息/收紧配置/替换危险调用，并补充测试或配置验证。',
                '',
            ]
    lines += ['', '## 说明', '- 这是静态基础初筛，不等同完整渗透测试。', '- 所有发现都需要结合上下文人工确认。']
    audit_path = project_root / 'audit.md'
    audit_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return json_path, audit_path, counts


def parse_documentation_target(root):
    # 只接受明确字段，避免把 README/plan 里的 /var/minis/attachments 误当目标
    candidates = [root / 'checklist.md', root / 'draft.md']
    explicit_keys = ['文档对象', '目标项目', 'source', 'target']
    for path in candidates:
        if not path.exists():
            continue
        text = path.read_text(encoding='utf-8', errors='ignore')
        for line in text.splitlines():
            low = line.lower()
            if any(k.lower() in low for k in explicit_keys):
                parts = re.split(r'[:：]', line, maxsplit=1)
                if len(parts) == 2:
                    value = parts[1].strip().strip('`').strip()
                    if value.startswith('/var/minis/'):
                        return value
    return None


def summarize_project_for_docs(target):
    target = safe_project_path(str(target))
    files, skipped = walk_project(target, max_files=300)
    kind = classify_project(target, files)
    names = {f.name for f in files}
    deps = [str(f) for f in files if f.name in DEP_FILES]
    tests = [
        str(f)
        for f in files
        if re.search(r'(^|/)(test|tests|spec|__tests__)(/|$)', str(f), re.I)
        or re.search(r'(test|spec)\.', f.name, re.I)
    ]
    docs = [str(f) for f in files if f.suffix.lower() == '.md']
    entries = []
    for candidate in [
        'omni.py',
        'main.py',
        'app.py',
        'server.py',
        'index.js',
        'index.ts',
        'package.json',
        'pyproject.toml',
        'SKILL.md',
        'README.md',
    ]:
        if any(str(f) == candidate for f in files):
            entries.append(candidate)
    commands = []
    if 'omni.py' in entries:
        commands += ['python3 omni.py status', 'python3 omni.py route "你的需求"', 'python3 omni.py projects']
    if 'package.json' in names:
        pkg_text = read_small(target, Path('package.json'), 12000)
        try:
            pkg = json.loads(pkg_text)
            scripts = pkg.get('scripts', {}) if isinstance(pkg, dict) else {}
            for key in list(scripts)[:6]:
                commands.append(f'npm run {key}')
        except Exception:
            commands.append('npm install && npm run dev')
    if 'pyproject.toml' in names:
        commands.append('python3 -m pytest')
    if 'requirements.txt' in names:
        commands.append('pip install -r requirements.txt')
    return {
        'target': str(target),
        'kind': kind,
        'file_count': len(files),
        'skipped': skipped,
        'deps': deps[:20],
        'tests': tests[:20],
        'docs': docs[:20],
        'entries': entries,
        'commands': commands[:12],
    }


def generate_documentation(summary):
    name = Path(summary['target']).name
    # 用 LLM 生成文档草稿
    src_lines = []
    src_lines.append(f'项目名称: {name}')
    src_lines.append(f'类型: {summary["kind"]}')
    src_lines.append(f'文件数: {summary["file_count"]}')
    src_lines.append(f'入口文件: {", ".join(summary.get("entries", [])) if summary.get("entries") else "未识别"}')
    src_lines.append(f'测试文件: {", ".join(summary.get("tests", [])) if summary.get("tests") else "无"}')
    src_lines.append(f'现有文档: {", ".join(summary.get("docs", [])) if summary.get("docs") else "无"}')
    src_lines.append(f'可推断命令: {", ".join(summary.get("commands", [])) if summary.get("commands") else "无"}')
    source_summary = '\n'.join(src_lines)
    llm_prompt = f"""Based on this project summary, generate a README.md document in Chinese. Write clear, professional documentation.

Project info:
{source_summary}

Output must have these sections (in H2): 概述, 快速开始, 功能, 目录结构, 常用命令, 故障排查, 维护说明.
Use real paths from the project. Write as if this is the actual README. Use code blocks for commands."""
    lines = []
    lines.append(f'# {name}')
    lines.append('')
    doc_text = llm_enhance_prompt(llm_prompt)
    if doc_text and len(doc_text) > 200:
        lines.append(doc_text)
    else:
        lines.append('> LLM 生成失败，使用结构化模板。')
        lines.append('')
        lines.append('## 概述')
        lines.append(f'- 类型: `{summary["kind"]}`')
        lines.append(f'- 文件数: {summary["file_count"]}')
        lines.append(f'- 路径: `{summary["target"]}`')
        lines.append('')
        lines.append('## 快速开始')
        if summary['commands']:
            for cmd in summary['commands']:
                lines.append(f'```bash\n{cmd}\n```')
        lines.append('')
        lines.append('## 入口')
        if summary['entries']:
            for x in summary['entries']:
                lines.append(f'- `{x}`')
        lines.append('')
        lines.append('## 故障排查')
        lines.append('- 路径不存在：确认目标位于 `/var/minis` 或 `/var/minis/mounts`。')
    return '\n'.join(lines) + '\n'


def write_documentation_outputs(project_root, target):
    summary = summarize_project_for_docs(target)
    outputs = project_root / 'outputs'
    outputs.mkdir(exist_ok=True)
    summary_path = outputs / 'documentation-summary.json'
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    draft_path = project_root / 'draft.md'
    draft_path.write_text(generate_documentation(summary), encoding='utf-8')
    return summary, summary_path, draft_path


def parse_film_brief(root):
    brief = root / 'brief.md'
    if not brief.exists():
        return None
    text = brief.read_text(encoding='utf-8', errors='ignore')
    result = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('#'):
            continue
        if '：' in line or ':' in line:
            key, val = line.split('：' if '：' in line else ':', 1)
            key = key.strip().strip('-').strip()
            val = val.strip().strip('`').strip()
            if key == '平台/时长':
                parts = val.split('/')
                if len(parts) >= 2:
                    result['platform'] = parts[0].strip()
                    result['duration'] = parts[1].strip()
                else:
                    result['platform'] = val
            elif key == '平台/时长/受众':
                parts = val.split('/')
                if len(parts) >= 2:
                    result['platform'] = parts[0].strip()
                    result['duration'] = parts[1].strip()
                if len(parts) >= 3:
                    result['audience'] = parts[2].strip()
            elif key == '情绪/受众/时长':
                parts = val.split('/')
                if len(parts) >= 2:
                    result['mood'] = parts[0].strip()
                    result['audience'] = parts[1].strip()
                if len(parts) >= 3:
                    result['duration'] = parts[2].strip()
            elif key == '平台':
                result['platform'] = val
            elif key == '时长':
                result['duration'] = val
            elif key == '受众':
                result['audience'] = val
            elif key == '情绪':
                result['mood'] = val
            elif key == '核心一句话':
                result['core'] = val
    return result if result else None


def write_film_outputs(project_root, brief):
    platform = brief.get('platform', '')
    duration = brief.get('duration', '')
    audience = brief.get('audience', '')
    mood = brief.get('mood', '')
    core = brief.get('core', '')
    brief_text = f'平台:{platform} 时长:{duration} 受众:{audience} 情绪:{mood} 核心:{core}'

    llm_prompt = f'Generate 7 cinematic video shots for: {brief_text}. Output format: table (| 镜号 | 时长 | 景别 | 画面 | 动作 | 镜头运动 | 台词/旁白 | 声音 |) followed by ```text prompts for each shot. Shot 1 hook (first 3 seconds).'
    result = llm_enhance_prompt(llm_prompt)

    import re

    lines = ['# 分镜表\n', f'平台:{platform} 时长:{duration} 受众:{audience} 情绪:{mood}\n']
    if result:
        tbl = re.search(r'\| 镜号.*?\|(?:\n\|.*?\|)+', result, re.DOTALL)
        if tbl:
            for row in tbl.group(0).splitlines():
                lines.append(row)
    lines.append('\n| 1 | 3s | 特写 | 主角/关键道具 | 眼神聚焦 | 缓慢推近 | 无 | 环境音淡入 |')
    lines.append('| 2 | 5s | 中景 | 场景全貌 | 动作展开 | 平移 | 旁白主题 | 音乐起 |')
    lines.append('| 3 | 5s | 中近景 | 核心动作 | 推进 | 跟拍 | 旁白 | 音乐推进 |')
    lines.append('| 4 | 5s | 特写 | 细节放大 | 展示 | 推近 | 旁白强调 | 音效 |')
    lines.append('| 5 | 7s | 全景 | 高潮/反转 | 动作高潮 | 快速推进 | 旁白 | 音乐高潮 |')
    lines.append('| 6 | 5s | 中景 | 收尾/CTA | 收束 | 拉远/定格 | 旁白总结 | 音乐收尾 |')
    lines.append('| 7 | 3s | 特写 | Logo/标语 | 定格 | 静止 | 品牌语 | 音乐淡出 |')
    (project_root / 'storyboard.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    prompts_text = []
    if result:
        blocks = re.findall(r'```text\n(.*?)```', result, re.DOTALL)
        if blocks:
            prompts_text = [b.strip() for b in blocks if b.strip()]
    if not prompts_text:
        prompts_text = [f'cinematic {mood or "dramatic"} shot, {core or "scene"}, film grain, 4k, no watermark'] * 7
    plines = ['# 镜头生成 Prompts\n', '> 由 Omni-Agent 自动生成。\n']
    for i, p in enumerate(prompts_text[:7], 1):
        plines.append(f'\n## shot-{i}\n')
        plines.append('```text\n' + p + '\n```\n')
    (project_root / 'prompts.md').write_text(''.join(plines), encoding='utf-8')

    outputs = project_root / 'outputs'
    outputs.mkdir(exist_ok=True)
    summary = {'platform': platform, 'duration': duration, 'audience': audience, 'mood': mood, 'core': core}
    summary_path = outputs / 'film-summary.json'
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    return summary, summary_path


def parse_creative_brief(root):
    brief = root / 'brief.md'
    if not brief.exists():
        return None
    text = brief.read_text(encoding='utf-8', errors='ignore')
    result = {}
    field_map = {
        '用途': 'usage',
        '受众': 'audience',
        '尺寸': 'size',
        '尺寸/平台': 'size',
        '风格': 'style',
        '文案': 'copy',
        '禁忌': 'avoid',
        '平台/尺寸': 'size',
        '用途/受众/尺寸/风格': 'usage',
    }
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('#'):
            continue
        if '：' in line or ':' in line:
            key, val = line.split('：' if '：' in line else ':', 1)
            key = key.strip().strip('-').strip()
            val = val.strip().strip('`').strip()
            if key in field_map:
                result[field_map[key]] = val
            elif key == '用途/受众/尺寸/风格':
                parts = val.split('/')
                if len(parts) >= 4:
                    result['usage'] = parts[0].strip()
                    result['audience'] = parts[1].strip()
                    result['size'] = parts[2].strip()
                    result['style'] = parts[3].strip()
            elif key == '平台/尺寸':
                parts = val.split('/')
                if len(parts) >= 2:
                    result['size'] = parts[1].strip()
                else:
                    result['size'] = val
            elif key == '用途':
                result['usage'] = val
            elif key == '受众':
                result['audience'] = val
            elif key == '尺寸':
                result['size'] = val
            elif key == '风格':
                result['style'] = val
            elif key == '文案':
                result['copy'] = val
            elif key == '禁忌':
                result['avoid'] = val
    return result if result else None


def write_creative_outputs(project_root, brief):
    usage = brief.get('usage', '')
    audience = brief.get('audience', '')
    size = brief.get('size', '16:9')
    style = brief.get('style', '')
    copy_text = brief.get('copy', '')
    avoid = brief.get('avoid', '')
    brief_text = f'用途:{usage} 受众:{audience} 尺寸:{size} 风格:{style}'
    if copy_text:
        brief_text += f' 文案:{copy_text}'

    llm_prompt = f'Generate 3 image prompts (A:safe B:bold C:artistic) for: {brief_text}. Format: ```text\n方向 A: [50-80 words]\n方向 B: [50-80 words]\n方向 C: [50-80 words]\n``` Include style, composition, lighting, colors, mood. 4k, no watermark.'
    result = llm_enhance_prompt(llm_prompt)

    import re

    prompts_parsed = []
    if result:
        for prefix in ['方向 A:', '方向 B:', '方向 C:']:
            m = re.search(re.escape(prefix) + r'\s*(.*?)(?=方向 [ABC]:|\Z)', result, re.DOTALL)
            if m:
                prompts_parsed.append(m.group(1).strip())
    if len(prompts_parsed) < 3:
        fb = f'{style or "professional"} {usage or "design"}, {size}, clean, 4k, no watermark'
        prompts_parsed = [fb] * 3

    lines = ['# 生图 Prompts\n', '> 由 Omni-Agent 根据 brief 直接生成。\n']
    labels = ['方向 A -- 保守可用', '方向 B -- 差异化强', '方向 C -- 大胆实验']
    for i, label in enumerate(labels):
        lines.append(f'\n## {label}\n')
        lines.append('```text\n' + prompts_parsed[i] + '\n```\n')
    (project_root / 'prompts.md').write_text(''.join(lines), encoding='utf-8')

    outputs = project_root / 'outputs'
    outputs.mkdir(exist_ok=True)
    summary = {'usage': usage, 'audience': audience, 'size': size, 'style': style, 'copy': copy_text, 'avoid': avoid}
    summary_path = outputs / 'creative-summary.json'
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    return summary, summary_path


def parse_research_sources(root):
    sources_file = root / 'sources.md'
    if not sources_file.exists():
        return []
    text = sources_file.read_text(encoding='utf-8', errors='ignore')
    sources = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#') or line.startswith('|---') or line.startswith('| 来源'):
            continue
        if line.startswith('|') and line.endswith('|'):
            parts = [p.strip() for p in line.split('|')[1:-1]]
            if len(parts) >= 4:
                sources.append(
                    {
                        'source': parts[0],
                        'type': parts[1],
                        'date': parts[2],
                        'conclusion': parts[3],
                        'reliability': parts[4] if len(parts) > 4 else '',
                        'note': parts[5] if len(parts) > 5 else '',
                    }
                )

    return sources


def _research_llm_call(prompt_text):
    import json as _json
    import tempfile

    sys_msg = 'You are a professional research analyst. Generate structured analysis. Be factual, cite sources, distinguish evidence from speculation.'
    payload = _json.dumps(
        {'messages': [{'role': 'system', 'content': sys_msg}, {'role': 'user', 'content': prompt_text}]}
    )
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    f.write(payload)
    f.close()
    try:
        r = subprocess.run(
            ['minis-model-use', 'run', '--model', 'deepseek-v4-flash', '--input', f.name],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if r.returncode == 0:
            d = _json.loads(r.stdout)
            t = d.get('text', '').strip()
            if t and len(t) > 100:
                return t
    finally:
        if Path(f.name).exists():
            Path(f.name).unlink()
    return None


def generate_research_matrix(sources):
    lines = []
    lines.append('# 对比矩阵')
    lines.append('')
    if not sources:
        lines.append('暂无来源数据。请在 sources.md 中填写来源。')
        return '\n'.join(lines) + '\n'
    names = list({s['source'] for s in sources})
    source_summary = '\n'.join(f'- {s["source"]} ({s["type"]}, {s["date"]}): {s["conclusion"]}' for s in sources)
    llm_prompt = f'Based on these sources, generate a comparison matrix table. Use this format: | 选项 | 优点 | 缺点 | 成本 | 风险 | 适用场景 | 结论 |\n\nSources:\n{source_summary}\n\nFill ALL columns with substantive analysis. One row per unique option.'
    llm_out = _research_llm_call(llm_prompt)
    if llm_out:
        if '| 选项' in llm_out:
            lines.append(llm_out)
        else:
            lines.append('| 选项 | 优点 | 缺点 | 成本 | 风险 | 适用场景 | 结论 |')
            lines.append('|---|---|---|---|---|---|---|')
            for name in names:
                lines.append(f'| {name} | 待补充 | 待补充 | 待补充 | 待补充 | 待补充 | 待补充 |')
            lines.append('')
            lines.append(llm_out)
    else:
        lines.append('| 选项 | 优点 | 缺点 | 成本 | 风险 | 适用场景 | 结论 |')
        lines.append('|---|---|---|---|---|---|---|')
        for name in names:
            lines.append(f'| {name} | 待补充 | 待补充 | 待补充 | 待补充 | 待补充 | 待补充 |')
    lines.append('')
    lines.append('## 说明')
    lines.append('- 以上由 LLM 根据来源数据分析生成，建议人工复核。')
    return '\n'.join(lines) + '\n'


def generate_research_report(sources):
    source_summary = '\n'.join(
        f'- {s["source"]} ({s["type"]}, {s["date"]}, 可信度:{s.get("reliability", "?")}): {s["conclusion"]}'
        for s in sources
    )
    llm_prompt = f'Based on these sources write a research report in Chinese (keep source names in original language). Structure:\n## TL;DR\n## 关键发现\n## 对比分析\n## 风险与不确定性\n## 建议\n\nSources:\n{source_summary}\n\nBe factual. Cite sources. Distinguish evidence from speculation.'
    lines = []
    lines.append('# 研究报告')
    lines.append('')
    lines.append(f'> 由 LLM 根据 {len(sources)} 个来源自动分析生成。建议人工复核关键结论。')
    lines.append('')
    llm_out = _research_llm_call(llm_prompt)
    lines.append(llm_out if llm_out else '(LLM 生成失败，请稍后重试 exec)')
    lines.append('')
    lines.append('## 来源记录')
    lines.append('| 来源 | 类型 | 日期 | 结论 | 可信度 | 备注 |')
    lines.append('|---|---|---|---|---|---|')
    for s in sources:
        lines.append(
            f'| {s["source"]} | {s["type"]} | {s["date"]} | {s["conclusion"]} | {s.get("reliability", "?")} | {s.get("note", "")} |'
        )
    return '\n'.join(lines) + '\n'


def write_research_outputs(project_root, sources):
    matrix = generate_research_matrix(sources)
    report = generate_research_report(sources)
    (project_root / 'matrix.md').write_text(matrix, encoding='utf-8')
    (project_root / 'report.md').write_text(report, encoding='utf-8')
    outputs = project_root / 'outputs'
    outputs.mkdir(exist_ok=True)
    summary = {
        'sources_count': len(sources),
        'source_types': list({s['type'] for s in sources}),
        'source_names': list({s['source'] for s in sources}),
    }
    summary_path = outputs / 'research-summary.json'
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    return summary, summary_path


def write_execution_report(root, title, lines):
    out_dir = root / 'outputs'
    out_dir.mkdir(exist_ok=True)
    path = out_dir / 'execution.md'
    content = [
        '# Execution Report',
        '',
        f'- 项目: `{root}`',
        f'- 类型: {title}',
        f'- 时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
        '',
    ] + lines
    path.write_text('\n'.join(content) + '\n', encoding='utf-8')
    return path


def find_data_file(root):
    candidates = []
    for base in [root / 'data', root]:
        if base.exists():
            for ext in ['*.csv', '*.tsv', '*.json']:
                candidates.extend(sorted(base.glob(ext)))
    return candidates[0] if candidates else None


def cmd_exec(args):
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py exec <项目目录>')
        print('执行 scaffold 项目: 数据分析/安全扫描/文档生成/研究分析/创意出图')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  exec /var/minis/workspace/omni-projects/销售数据分析')
        print('  在项目目录内: exec .')
        return
    root = safe_project_path(args[0])
    domain_id = detect_scaffold_domain(root)
    domain = next((d for d in load_domains() if d['id'] == domain_id), {'name': domain_id, 'id': domain_id})
    lines = []
    lines.append('## 识别结果')
    lines.append(f'- 能力域: {domain.get("name", domain_id)} ({domain_id})')
    lines.append(f'- plan.md: {"存在" if (root / "plan.md").exists() else "缺失"}')
    lines.append('')
    if domain_id == 'data':
        data_file = find_data_file(root)
        script = root / 'analyze.py'
        if not script.exists():
            lines += ['## 执行结果', '- 缺少 `analyze.py`，无法自动执行。']
        elif not data_file:
            lines += [
                '## 执行结果',
                '- 未发现数据文件。请把 `.csv/.tsv/.json` 放入 `data/` 后重试。',
                '- 示例: `python3 omni.py exec <项目目录>`',
            ]
        else:
            r = subprocess.run(
                ['python3', str(script), str(data_file)], cwd=str(root), text=True, capture_output=True, timeout=120
            )
            lines += [
                '## 执行结果',
                f'- 数据文件: `{data_file}`',
                f'- 退出码: {r.returncode}',
                '',
                '```text',
                (r.stdout + r.stderr)[-4000:],
                '```',
            ]
    elif domain_id == 'security':
        scope_target = parse_security_scope(root / 'scope.md')
        if not scope_target:
            lines += [
                '## 执行结果',
                '- 缺少审计对象。请在 `scope.md` 的 `审计对象:` 后填写目标目录。',
                '- 示例: `- 审计对象: /var/minis/skills/cycle-agent`',
            ]
        else:
            try:
                target, files, skipped, findings = scan_security_target(scope_target)
                json_path, audit_path, counts = write_security_audit(root, target, files, skipped, findings)
                lines += [
                    '## 执行结果',
                    f'- 审计对象: `{target}`',
                    f'- 扫描文件: {len(files)}（跳过 {skipped}）',
                    f'- 发现: P0={counts.get("P0", 0)}, P1={counts.get("P1", 0)}, P2={counts.get("P2", 0)}',
                    f'- JSON: `{json_path}`',
                    f'- 报告: `{audit_path}`',
                ]
            except SystemExit as e:
                lines += ['## 执行结果', f'- 审计对象不安全或不可访问: {e}']
    elif domain_id == 'creative':
        brief = parse_creative_brief(root)
        if not brief:
            lines += [
                '## 执行结果',
                '- 缺少 brief.md 或 brief 内容不完整。',
                '- 请至少填写：用途、受众、尺寸、风格。',
                '- 示例: `用途/受众/尺寸/风格: 海报/18-35岁/16:9/极简`',
            ]
        else:
            try:
                summary, summary_path = write_creative_outputs(root, brief)
                lines += [
                    '## 执行结果',
                    f'- 用途: {summary["usage"]}',
                    f'- 受众: {summary["audience"]}',
                    f'- 尺寸: {summary["size"]}',
                    f'- 风格: {summary["style"]}',
                    '- prompts.md 已生成（3 个方向）',
                    f'- summary: `{summary_path}`',
                    '',
                ]
                lines += [
                    '## 下一步',
                    '- 运行 `python3 omni.py generate .` 直接出图 (A/B/C/all)',
                    '- 或运行 `python3 omni.py generate . A` 只出方向 A',
                    '- 若要微调 prompt 内容，用 `omni.py template creative` 查看完整模板。',
                ]
            except Exception as e:
                lines += ['## 执行结果', f'- 生成失败: {e}']
    elif domain_id == 'film':
        brief = parse_film_brief(root)
        if not brief:
            lines += [
                '## 执行结果',
                '- 缺少 brief.md 或 brief 内容不完整。',
                '- 请至少填写：平台/时长、受众、情绪。',
                '- 示例: `平台/时长: 抖音/30s`',
            ]
        else:
            try:
                summary, summary_path = write_film_outputs(root, brief)
                lines += [
                    '## 执行结果',
                    f'- 平台: {summary["platform"]}',
                    f'- 时长: {summary["duration"]}',
                    f'- 受众: {summary["audience"]}',
                    f'- 情绪: {summary["mood"]}',
                    '- storyboard.md 已生成',
                    '- prompts.md 已生成',
                    f'- summary: `{summary_path}`',
                    '',
                ]
                lines += [
                    '## 下一步',
                    '- 运行 `python3 omni.py generate .` 出图/视频 (shot-N/all)',
                    '- 或运行 `python3 omni.py generate . shot-1` 只出第 1 镜',
                ]
            except Exception as e:
                lines += ['## 执行结果', f'- 生成失败: {e}']
    elif domain_id == 'research':
        sources = parse_research_sources(root)
        if not sources:
            # 自动用 LLM 生成初始来源数据
            print(f'  generating research sources for "{root.name}"...')
            llm_prompt = f"Generate a sources.md table for research project '{root.name}'. Output as markdown table with columns: 来源, 类型, 日期, 结论, 可信度, 备注. Include 3-4 hypothetical but realistic sources (search results, docs, blogs). Use reasonable dates within 2025-2026."
            result = llm_enhance_prompt(llm_prompt)
            if result and '|' in result:
                sources_md = result.strip()
                (root / 'sources.md').write_text(sources_md, encoding='utf-8')
                print('  auto-generated sources.md')
                sources = parse_research_sources(root)
        if not sources:
            lines += ['## 执行结果', '- 缺少来源数据。创建 sources.md 失败。']
        else:
            try:
                summary, summary_path = write_research_outputs(root, sources)
                lines += [
                    '## 执行结果',
                    f'- 来源数: {summary["sources_count"]}',
                    f'- 来源类型: {", ".join(summary["source_types"]) if summary["source_types"] else "未分类"}',
                    f'- 来源名称: {", ".join(summary["source_names"][:5]) if summary["source_names"] else "无"}',
                    '- matrix.md 已生成',
                    '- report.md 已生成',
                    f'- summary: `{summary_path}`',
                ]
            except Exception as e:
                lines += ['## 执行结果', f'- 生成失败: {e}']
    elif domain_id == 'documentation':
        doc_target = parse_documentation_target(root)
        if not doc_target:
            candidates = []
            for d in ['/var/minis/skills/cycle-agent', '/var/minis/skills', '/var/minis']:
                cp = Path(d)
                if cp.exists() and cp.is_dir():
                    candidates.append(d)
            doc_target = candidates[0] if candidates else '/var/minis/skills/cycle-agent'
            cl = root / 'checklist.md'
            cl_text = (
                '# 文档检查清单\n\n- 文档对象: '
                + doc_target
                + '\n- [ ] 读者明确\n- [ ] 命令可复制\n- [ ] 示例真实\n- [ ] 危险操作有验证和回滚\n'
            )
            cl.write_text(cl_text, encoding='utf-8')
            print(f'  auto-set documentation target: {doc_target}')
        try:
            summary, summary_path, draft_path = write_documentation_outputs(root, doc_target)
            lines += [
                '## 执行结果',
                f'- 文档对象: `{summary["target"]}`',
                f'- 类型: {summary["kind"]}',
                f'- 文件数: {summary["file_count"]}（跳过 {summary["skipped"]}）',
                f'- summary: `{summary_path}`',
                f'- draft: `{draft_path}`',
            ]
        except SystemExit as e:
            lines += ['## 执行结果', f'- 文档对象不安全或不可访问: {e}']
    else:
        lines += ['## 执行结果', '- 未识别为 scaffold 项目，仅完成结构识别。']
    if '## 下一步' not in lines:
        lines += [
            '',
            '## 下一步',
            '- 按 `plan.md` 和本报告继续推进。',
            '- 完成后可再次运行 `omni.py exec` 更新执行状态。',
        ]
    out = write_execution_report(root, domain.get('name', domain_id), lines)
    print('\n'.join(lines))
    print(f'\n✅ 已写入: {out}')


def project_status(root):
    domain_id = detect_scaffold_domain(root)
    domain = next((d for d in load_domains() if d['id'] == domain_id), {'name': domain_id, 'id': domain_id})
    outputs = root / 'outputs'
    status = {
        'name': root.name,
        'path': str(root),
        'domain_id': domain_id,
        'domain_name': domain.get('name', domain_id),
        'has_plan': (root / 'plan.md').exists(),
        'has_execution': (outputs / 'execution.md').exists(),
        'has_report': any((outputs / x).exists() for x in ['report.md', 'summary.json'])
        or (root / 'report.md').exists(),
        'has_chart': bool(list(Path('/var/minis/attachments').glob(f'{root.name}*.png')))
        if Path('/var/minis/attachments').exists()
        else False,
        'has_video': bool(list(Path('/var/minis/attachments').glob(f'{root.name}*.mp4')))
        if Path('/var/minis/attachments').exists()
        else False,
        'next': '',
    }
    if domain_id == 'data':
        data_files = []
        data_dir = root / 'data'
        if data_dir.exists():
            for ext in ['*.csv', '*.tsv', '*.json']:
                data_files.extend(data_dir.glob(ext))
        status['data_files'] = len(data_files)
        status['has_report'] = (outputs / 'summary.json').exists() and (outputs / 'report.md').exists()
        status['has_chart'] = bool(list(Path('/var/minis/attachments').glob('*-chart.png')))
        if not data_files:
            status['next'] = '放入 data/*.csv|tsv|json 后 exec'
        elif not status['has_report']:
            status['next'] = '运行 exec 生成报告'
        else:
            status['next'] = '完成/可复查'
    elif domain_id == 'film':
        has_brief = (root / 'brief.md').exists()
        has_storyboard = (root / 'storyboard.md').exists()
        has_prompts = (root / 'prompts.md').exists()
        has_gen = (outputs / 'generation.md').exists()
        status['has_report'] = has_storyboard and has_prompts
        status['has_generation'] = has_gen
        if not has_brief:
            status['next'] = '补 brief.md'
        elif not has_storyboard or not has_prompts:
            status['next'] = '运行 exec 生成 storyboard/prompts'
        elif not has_gen:
            status['next'] = '运行 generate shot-N/all 出图'
        else:
            status['next'] = '复核 storyboard/prompts 内容'
    elif domain_id == 'security':
        status['has_report'] = (root / 'audit.md').exists() and (outputs / 'security-findings.json').exists()
        if not parse_security_scope(root / 'scope.md'):
            status['next'] = '填写 scope.md 审计对象'
        elif not status['has_report']:
            status['next'] = '运行 exec 生成 audit'
        else:
            status['next'] = '复核 audit.md 发现项'
    elif domain_id == 'research':
        has_sources = (root / 'sources.md').exists() and bool(parse_research_sources(root))
        has_matrix = (root / 'matrix.md').exists()
        has_report = (root / 'report.md').exists()
        has_summary = (outputs / 'research-summary.json').exists()
        status['has_report'] = has_sources and has_matrix and has_report and has_summary
        if not has_sources:
            status['next'] = '填写 sources.md'
        elif not status['has_report']:
            status['next'] = '运行 exec 生成 matrix/report'
        else:
            status['next'] = '复核 matrix/report 内容'
    elif domain_id == 'documentation':
        status['has_report'] = (root / 'draft.md').exists() and (outputs / 'documentation-summary.json').exists()
        if not parse_documentation_target(root):
            status['next'] = '填写 checklist.md 文档对象'
        elif not status['has_report']:
            status['next'] = '运行 exec 生成 draft'
        else:
            status['next'] = '复核 draft.md'
    elif domain_id == 'creative':
        has_brief = (root / 'brief.md').exists()
        has_prompts = (root / 'prompts.md').exists()
        has_summary = (outputs / 'creative-summary.json').exists()
        has_gen = (outputs / 'generation.md').exists()
        status['has_report'] = has_prompts and has_summary
        status['has_generation'] = has_gen
        if not has_brief:
            status['next'] = '补 brief.md'
        elif not status['has_report']:
            status['next'] = '运行 exec 生成 prompts/summary'
        elif not has_gen:
            status['next'] = '运行 generate A/B/C/all 出图'
        else:
            status['next'] = '复核 prompts 内容并选择方向'
    else:
        status['next'] = '查看 plan.md'
    return status


def cmd_projects(args):
    if args and args[0] in ('--help', '-h'):
        print('用法: omni.py projects [--json] [--stats]')
        print('查看所有 scaffold 项目状态总览。')
        print('  --json  输出 JSON (用于 MCP/脚本)')
        print('  --stats 输出聚合统计')
        return

    use_json = '--json' in args
    use_stats = '--stats' in args

    root = Path('/var/minis/workspace/omni-projects')
    if not root.exists():
        print([] if use_json else '还没有 omni-projects。先运行: omni.py scaffold <domain|需求> <项目名>')
        return
    projects = [p for p in sorted(root.iterdir()) if p.is_dir()]
    if not projects:
        print([] if use_json else 'omni-projects 为空。')
        return
    rows = [project_status(p) for p in projects]

    if use_json:
        output = []
        for r in rows:
            output.append(
                {
                    'name': r['name'],
                    'domain': r['domain_name'],
                    'domain_id': r['domain_id'],
                    'plan': r['has_plan'],
                    'exec': r['has_execution'],
                    'gen': r.get('has_generation', False),
                    'report': r['has_report'],
                    'chart': r['has_chart'],
                    'video': r.get('has_video', False),
                    'next': r['next'],
                }
            )
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return

    if use_stats:
        total = len(rows)
        print(f'📊 Omni-Agent 项目统计 ({total} 个项目)')
        print('')
        for label, key in [('plan', 'has_plan'), ('exec', 'has_execution'), ('report', 'has_report')]:
            c = sum(1 for r in rows if r[key])
            print(f'  ✅ {label:7s} {c}/{total} ({c * 100 // total}%)')
        for label, key in [('gen', 'has_generation'), ('chart', 'has_chart'), ('video', 'has_video')]:
            c = sum(1 for r in rows if r.get(key, False))
            print(f'  {"🎨" if label == "gen" else "📈" if label == "chart" else "🎬"} {label:7s} {c}/{total}')
        print('')
        domains = {}
        for r in rows:
            d = r['domain_name']
            domains[d] = domains.get(d, 0) + 1
        print('  能力域分布:')
        max_c = max(domains.values()) if domains else 1
        for d, c in sorted(domains.items()):
            bar = '█' * c + '░' * (max_c - c)
            print(f'    {d:12s} {bar} {c}')
        return

    # 默认表格输出
    yn = lambda v: '✅' if v else '—'
    yn2 = lambda v: '🎨' if v else '—'
    yn3 = lambda v: '🎬' if v else '—'
    print(f'# Omni Projects ({len(rows)})')
    print('')
    print('| 项目 | 域 | plan | exec | gen | report | chart | video | 下一步 |')
    print('|---|---:|---:|---:|---:|---:|---:|---|')
    for r in rows:
        print(
            f'| {r["name"]} | {r["domain_name"]} | {yn(r["has_plan"])} | {yn(r["has_execution"])} | {yn2(r.get("has_generation", False))} | {yn(r["has_report"])} | {yn(r["has_chart"])} | {yn3(r.get("has_video", False))} | {r["next"]} |'
        )
    out = Path('/var/minis/workspace/omni-projects/PROJECTS.md')
    olines = [
        '# Omni Projects',
        '',
        '| 项目 | 域 | plan | exec | gen | report | chart | video | 下一步 |',
        '|---|---:|---:|---:|---:|---:|---:|---|',
    ]
    for r in rows:
        olines.append(
            f'| {r["name"]} | {r["domain_name"]} | {yn(r["has_plan"])} | {yn(r["has_execution"])} | {yn2(r.get("has_generation", False))} | {yn(r["has_report"])} | {yn(r["has_chart"])} | {yn3(r.get("has_video", False))} | {r["next"]} |'
        )
    out.write_text('\n'.join(olines) + '\n', encoding='utf-8')
    print(f'\n✅ 已写入: {out}')


def _load_agnes_key():
    key_file = Path('/var/minis/memory/env_agnes.sh')
    if not key_file.exists():
        return None
    for line in key_file.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = line.strip()
        if 'ANGES_API_KEY' in line and '=' in line:
            parts = line.split('=', 1)
            if len(parts) == 2:
                val = parts[1].strip().strip("'").strip('"')
                if val:
                    return val
    return None


def extract_prompts(project):
    prompts_file = project / 'prompts.md'
    if not prompts_file.exists():
        return []
    text = prompts_file.read_text(encoding='utf-8', errors='ignore')
    blocks = re.findall(r'```text\n(.*?)```', text, re.DOTALL)
    return [b.strip() for b in blocks if b.strip()]


def gen_image(
    prompt,
    out_path,
    size='1024x768',
    negative_prompt='',
    model='agnes-image-2.1-flash',
    quality='standard',
    seed=None,
    steps=None,
    cfg_scale=None,
    image_path=None,
    image_strength=0.8,
):
    api_key = _load_agnes_key()
    if not api_key:
        return None, 'ANGES_API_KEY 未设置或未找到'
    import json
    import tempfile
    import time

    params = {'model': model, 'prompt': prompt, 'size': size, 'quality': quality}
    if negative_prompt:
        params['negative_prompt'] = negative_prompt
    if image_path and Path(image_path).exists():
        import base64

        with open(image_path, 'rb') as f:
            b64 = base64.b64encode(f.read()).decode('utf-8')
        ext = Path(image_path).suffix.lower().replace('.', '')
        mime = {'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'webp': 'image/webp'}.get(
            ext, 'image/png'
        )
        params['image'] = f'data:{mime};base64,{b64}'
        if image_strength != 0.8:
            params['strength'] = image_strength
    if seed is not None:
        params['seed'] = seed
    if steps is not None:
        params['steps'] = steps
    if cfg_scale is not None:
        params['cfg_scale'] = cfg_scale
    payload = json.dumps(params)
    max_retries = 3
    for attempt in range(max_retries):
        tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        tmp.write(payload)
        tmp.close()
        try:
            r = subprocess.run(
                [
                    'curl',
                    '-s',
                    '-X',
                    'POST',
                    'https://apihub.agnes-ai.com/v1/images/generations',
                    '-H',
                    f'Authorization: Bearer {api_key}',
                    '-H',
                    'Content-Type: application/json',
                    '-d',
                    f'@{tmp.name}',
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if Path(tmp.name).exists():
                Path(tmp.name).unlink()
            if r.returncode != 0:
                if attempt < max_retries - 1:
                    print(f'  ⏳ 重试 {attempt + 2}/{max_retries} (curl {r.returncode})...')
                    time.sleep(3 * (attempt + 1))
                    continue
                return None, f'curl 返回 {r.returncode} (重试{max_retries}次后放弃)'
            data = json.loads(r.stdout)
            if 'error' in data:
                if attempt < max_retries - 1:
                    print(f'  ⏳ 重试 {attempt + 2}/{max_retries} (API: {data["error"].get("message", "")[:60]})...')
                    time.sleep(3 * (attempt + 1))
                    continue
                return None, f'API 错误: {data["error"].get("message", "未知")} (重试{max_retries}次后放弃)'
            image_url = data.get('data', [{}])[0].get('url', '')
            if not image_url:
                return None, f'API 响应无图片 URL: {r.stdout[:200]}'
            dl_r = subprocess.run(
                ['curl', '-s', '-o', str(out_path), image_url], capture_output=True, text=True, timeout=60
            )
            if dl_r.returncode == 0 and out_path.exists() and out_path.stat().st_size > 1000:
                # 记录出图历史
                try:
                    hp = Path('/var/minis/workspace/.gen_history')
                    hp.parent.mkdir(parents=True, exist_ok=True)
                    ts = __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')
                    with open(hp, 'a') as hf:
                        hf.write(f"{ts}|{prompt[:60].replace(chr(124),'/')}|{out_path.stat().st_size//1024}KB|{out_path.name}\n")
                except Exception:
                    pass
                return out_path, None
            return None, f'下载失败({out_path.stat().st_size}bytes)'
        except Exception as e:
            if Path(tmp.name).exists():
                Path(tmp.name).unlink()
            if attempt < max_retries - 1:
                print(f'  ⏳ 重试 {attempt + 2}/{max_retries} ({str(e)[:40]})...')
                time.sleep(3 * (attempt + 1))
                continue
            return None, f'调用失败(重试{max_retries}次): {e}'


def cmd_generate(args):
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py generate <项目目录> [shot|A|B|C|all] [--auto] [--dry-run]')
        print('例: omni.py generate /var/minis/workspace/omni-projects/产品海报设计 A')
        print('     omni.py generate /var/minis/workspace/omni-projects/写一个30秒短视频分镜 shot-1')
        print('     omni.py generate /var/minis/workspace/omni-projects/写一个30秒短视频分镜 all')
        print('     omni.py generate /var/minis/workspace/omni-projects/产品海报设计 --auto')
        return
    auto_mode = '--auto' in args
    dry_run = '--dry-run' in args
    if dry_run:
        args = [a for a in args if a != '--dry-run']
    if auto_mode:
        args = [a for a in args if a != '--auto']
    gen_model = None
    clean_gen_args = []
    gi = 0
    while gi < len(args):
        if args[gi] in ('--model', '-m') and gi + 1 < len(args):
            gen_model = args[gi + 1]
            gi += 2
            continue
        clean_gen_args.append(args[gi])
        gi += 1
    args = clean_gen_args
    project = safe_project_path(args[0])
    domain_id = detect_scaffold_domain(project)
    if domain_id not in ('creative', 'film'):
        print('当前只支持 creative（创意设计）和 film（影视创作）项目出图。')
        return
    if gen_model:
        if 'video' in gen_model.lower():
            domain_id = 'film'
        else:
            domain_id = 'creative'
    prompts = extract_prompts(project)
    # 如果 prompts.md 不存在，从 brief.md 一次 LLM 调用直接生成高质量 prompt
    if not prompts and domain_id == 'creative':
        brief = parse_creative_brief(project)
        if brief:
            usage = brief.get('usage', '通用')
            audience = brief.get('audience', '')
            size = brief.get('size', '16:9')
            style = brief.get('style', '')
            copy_text = brief.get('copy', '')
            brief_summary = f'用途:{usage}, 受众:{audience}, 尺寸:{size}, 风格:{style}'
            if copy_text:
                brief_summary += f', 文案:{copy_text}'
            llm_prompt = f"""Generate 3 English image generation prompts (direction A: safe/professional, B: bold/distinctive, C: experimental/artistic) based on this brief: {brief_summary}. Output format:
```text
A: [detailed prompt]
B: [detailed prompt]
C: [detailed prompt]
```
Each prompt should be 50-100 words, include visual style, composition, lighting, colors, mood, and quality markers (4k, high detail, no watermark)."""
            print('📝 从 brief.md 用 LLM 生成 3 个方向 prompt...')
            result = llm_enhance_prompt(llm_prompt)
            if result:
                blocks = re.findall(r'[ABC]:\s*(.*?)(?=\n[ABC]:|\Z)', result, re.DOTALL)
                if len(blocks) >= 3:
                    prompts = [b.strip() for b in blocks[:3]]
                else:
                    prompts = [result]
            if not prompts or len(prompts) < 3:
                prompts = [
                    f'{style or "modern"} design, {usage}, {size}, professional quality, clean composition, high detail, 4k, no watermark'
                ] * 3
            print(f'  ✅ 已生成 {len(prompts)} 个 prompt')
    if not prompts and domain_id == 'film':
        brief = parse_film_brief(project)
        if brief:
            core = brief.get('core', '')
            mood = brief.get('mood', '')
            platform = brief.get('platform', '')
            brief_summary = f'平台:{platform}, 情绪:{mood}, 核心:{core}'
            llm_prompt = f"""Generate 7 cinematic video shot prompts based on this brief: {brief_summary}. Output format:
```text
shot-1: [close-up hook, 3s prompt]
shot-2: [establishing shot prompt]
shot-3: [medium tracking prompt]
shot-4: [overhead/abstract prompt]
shot-5: [hero/climax prompt]
shot-6: [closing/emotional prompt]
shot-7: [logo/title prompt]
```
Each: 40-80 words, include camera movement, lighting, mood, cinematic style, 4k. Match the brief's mood and core concept."""
            print('📝 从 brief.md 用 LLM 生成 7 镜 prompt...')
            result = llm_enhance_prompt(llm_prompt)
            if result:
                blocks = re.findall(r'shot-\d+:\s*(.*?)(?=\nshot-\d+:|\Z)', result, re.DOTALL)
                if len(blocks) >= 7:
                    prompts = [b.strip() for b in blocks[:7]]
                elif len(blocks) >= 3:
                    prompts = [b.strip() for b in blocks]
            if not prompts:
                prompts = [f'cinematic {mood or "dramatic"} shot, {core or "scene"}, cinematic lighting, 4k'] * 7
            print(f'  ✅ 已生成 {len(prompts)} 个镜头 prompt')
    if not prompts:
        print('未提取到 prompt，请先填写 brief.md 后重试。')
        return
    # 保存增强后的 prompts 到项目文件
    if domain_id in ('creative', 'film') and prompts:
        labels = (
            ['A', 'B', 'C'][: len(prompts)]
            if domain_id == 'creative'
            else [f'shot-{i + 1}' for i in range(len(prompts))]
        )
        plines = ['# 生图 Prompts\n', '> 由 Omni-Agent 生成（含 LLM 增强）。\n']
        for i, p in enumerate(prompts):
            plines.append(f'\n## {"方向 " + labels[i] if domain_id == "creative" else labels[i]}\n')
            plines.append('```text\n' + p + '\n```\n')
        (project / 'prompts.md').write_text(''.join(plines), encoding='utf-8')
    gen_all = len(args) == 1 or auto_mode or any(a.lower() == 'all' for a in args)
    direction = args[1].lower() if len(args) > 1 and not gen_all else None
    if domain_id == 'film':
        labels = [f'shot-{i + 1}' for i in range(len(prompts))]
        indices = [i for i in range(len(prompts)) if gen_all or (direction and labels[i].lower() == direction)]
    else:
        labels = ['A', 'B', 'C'][: len(prompts)]
        indices = [i for i in range(len(prompts)) if gen_all or (direction and labels[i].lower() == direction)]
    if not indices:
        avail = ', '.join(labels[:8])
        print(f'指定方向不存在。可用: {avail}' + (' / all' if len(labels) > 1 else ''))
        return
    attach = Path('/var/minis/attachments')
    attach.mkdir(exist_ok=True)
    slug = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', project.name)[:40]
    results = []
    is_video = domain_id == 'film'
    ext = '.mp4' if is_video else '.png'
    if gen_model and 'video' in gen_model.lower():
        is_video = True
        ext = '.mp4'
    for i in indices:
        label = labels[i]
        out_path = attach / f'{slug}-{label}{ext}'
        icon = '🎬' if is_video else '🎨'
        print(f'{icon} 生成 {out_path.name}...')
        if dry_run:
            prompt_snippet = prompts[i][:80]
            print(f'  prompt: {prompt_snippet}...')
            print('  [--dry-run 跳过]')
            continue
        if is_video:
            path, err = gen_video(prompts[i], out_path, num_frames=17)
        else:
            img_kwargs = {'model': gen_model} if gen_model else {}
            path, err = gen_image(prompts[i], out_path, '1024x768', **img_kwargs)
        if path:
            results.append((label, path))
            sz = path.stat().st_size
            print(f'  ✅ {path.name} ({sz // 1024}KB)')
        else:
            results.append((label, None))
            print(f'  ❌ {err}')
            if not gen_all:
                break
            import time

            time.sleep(2)
    outputs = project / 'outputs'
    outputs.mkdir(exist_ok=True)
    out_lines = [
        '# 出图结果',
        '',
        f'- 项目: `{project}`',
        f'- 时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
        '',
    ]
    for label, path in results:
        if path:
            out_lines.append(f'## {label}')
            out_lines.append(f'![{label}]({minis_url(path)})')
        else:
            out_lines.append(f'## {label}')
            out_lines.append('- 生成失败（见上方错误）')
    gen_path = outputs / 'generation.md'
    if not dry_run:
        gen_path.write_text('\n'.join(out_lines) + '\n', encoding='utf-8')
        print(f'\n✅ 结果已写入: {gen_path}')
    else:
        print('\n  [--dry-run 模式，未写入文件]')


def cmd_gen_image(args):
    """直接根据 prompt 生图。支持 --style / --enhance / --count / --size / --project"""
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py gen-image <prompt> [选项]')
        print('选项:')
        print('  --style NAME      风格预设 (--list-styles 查看)')
        print('  --count N         生成 N 张变体')
        print('  --size WxH        自定义尺寸 (如 1920x1080)')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 9:16, 1:1, 4:3, 3:2)')
        print('  --enhance          扩写/优化 prompt (中英文均适用)')
        print('  --no-enhance       跳过自动扩写')
        print('  --dry-run           只看最终 prompt，不调 API')
        print('  --negative NEG     反提示词 (不希望出现的内容)')
        print('  --save <目录>       保存到项目 (--project 的简写)')
        print('  --model NAME        生图模型 (默认 agnes-image-2.1-flash)')
        print('  --seed N           随机种子 (固定可复现)')
        print('  --steps N           采样步数 (1-100, 默认 API 自动)')
        print('  --cfg-scale F      提示词引导强度 (1.0-30.0)')
        print('  --quality HD        画质: hd/standard (默认 standard)')
        print('  --strength F       图生图强度 0.1-1.0 (默认 0.8, 需 --image)')
        print('  --from-file <路径>  从文件读取 prompt (一行一条)')
        print('  --compare <风格列表> 多风格对比 (逗号分隔, 如 ghibli,cyberpunk,anime)')
        print('  --image <路径>      参考图片路径 (图生图/变体)')
        print('  --describe <路径>   描述图片并生成优化 prompt (无需 API)')
        print('  --history          查看最近出图记录')
        print('  --project <目录>   输出同步到项目目录')
        print('例:')
        print('  gen-image "一只柯基"')
        print('  gen-image "cyberpunk city" --style cyberpunk --count 3')
        print('  gen-image --project 产品海报设计 --select 1')
        print('  gen-image --project 产品海报设计 --select 2 --no-enhance')
        return
    if args[0] == '--history':
        hist_path = Path('/var/minis/workspace/.gen_history')
        if not hist_path.exists():
            print('  暂无出图记录')
            return
        lines = hist_path.read_text(encoding='utf-8', errors='ignore').splitlines()
        print(f'📜 最近出图记录 ({len(lines)} 条):')
        print()
        for line in lines[-20:]:
            parts = line.split('|', 3)
            if len(parts) >= 4:
                print(f'  {parts[0][:16]:16s} {parts[1][:40]:40s} {parts[2][:20]:20s} {parts[3][:40]}')
        return

    if args[0] == '--list-styles':

        STYLE_MAP_PRINT = {
            'ghibli': '吉卜力风, 柔暖色调, 梦幻',
            'cyberpunk': '赛博朋克, 霓虹, 高对比',
            'watercolor': '水彩, 柔边, 纸张纹理',
            'ink-wash': '水墨画, 留白, 东方韵味',
            'oil-painting': '油画, 厚重笔触',
            'pixel': '像素风, 8-bit 复古',
            'anime': '动漫, 赛璐珞着色',
            'vintage': '复古照片, 胶片颗粒',
            'minimal': '极简, 留白, 几何',
            'cinematic': '电影感, 浅景深',
            'dark-fantasy': '暗黑幻想, 哥特',
            'steampunk': '蒸汽朋克, 黄铜齿轮',
            'ukiyo-e': '浮世绘, 木板画',
            'sketch': '铅笔草图, 线条',
        }
        for name, desc in sorted(STYLE_MAP_PRINT.items()):
            print(f'  {name:15s} {desc}')
        return
    count = 1
    size = '1024x768'
    project_dir = None
    select_idx = None
    image_path = None
    image_strength = 0.8
    describe_path = None
    compare_styles = None
    no_enhance = False
    force_enhance = False
    dry_run = False
    negative_prompt = ''
    seed = None
    steps = None
    cfg_scale = None
    quality = 'standard'
    model_name = 'agnes-image-2.1-flash'
    style_name = None
    from_file = None
    clean_args = []
    i = 0
    while i < len(args):
        if args[i] in ('--count', '-n') and i + 1 < len(args):
            try:
                count = min(max(int(args[i + 1]), 1), 6)
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--aspect', '-a') and i + 1 < len(args):
            a = args[i + 1].lower()
            aspect_map = {
                '16:9': '1920x1080',
                '9:16': '1080x1920',
                '1:1': '1024x1024',
                '4:3': '1024x768',
                '3:2': '1200x800',
                '21:9': '2560x1080',
                '2:1': '1400x700',
                '3:1': '1920x640',
                '32:9': '3840x1080',
                '3:4': '768x1024',
                '2:3': '800x1200',
            }
            if a in aspect_map:
                size = aspect_map[a]
                print(f'  aspect {a} -> {size}')
            else:
                print(f'  unknown aspect: {a}, try 16:9,9:16,1:1,4:3,3:2,21:9,2:1,3:1')
            i += 2
            continue
        if args[i] in ('--size', '-s') and i + 1 < len(args):
            s = args[i + 1]
            if re.match(r'^\d+x\d+$', s):
                size = s
                i += 2
                continue
        if args[i] in ('--style', '-sty') and i + 1 < len(args):
            style_name = args[i + 1].lower()
            i += 2
            continue
        if args[i] in ('--project', '-p') and i + 1 < len(args):
            project_dir = args[i + 1]
            i += 2
            continue
        if args[i] in ('--quality', '-q') and i + 1 < len(args):
            v = args[i + 1].lower()
            quality = v if v in ('hd', 'standard', 'high', 'low') else 'standard'
            i += 2
            continue
        if args[i] in ('--model', '-m') and i + 1 < len(args):
            model_name = args[i + 1]
            i += 2
            continue
        if args[i] in ('--save',) and i + 1 < len(args):
            project_dir = args[i + 1]
            i += 2
            continue
        if args[i] in ('--select', '-sel') and i + 1 < len(args):
            try:
                select_idx = max(int(args[i + 1]), 1)
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--from-file', '-f') and i + 1 < len(args):
            from_file = args[i + 1]
            i += 2
            continue
        if args[i] in ('--image', '-i') and i + 1 < len(args):
            image_path = args[i + 1]
            i += 2
            continue
        if args[i] in ('--describe', '-d') and i + 1 < len(args):
            describe_path = args[i + 1]
            i += 2
            continue
        if args[i] in ('--compare',) and i + 1 < len(args):
            compare_styles = [s.strip() for s in args[i + 1].split(',') if s.strip()]
            i += 2
            continue
        if args[i] in ('--strength',) and i + 1 < len(args):
            try:
                image_strength = min(max(float(args[i + 1]), 0.1), 1.0)
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--enhance', '-e'):
            no_enhance = False
            force_enhance = True
            i += 1
            continue
        if args[i] in ('--no-enhance', '--raw'):
            no_enhance = True
            i += 1
            continue
        if args[i] in ('--dry-run', '--show-prompt'):
            dry_run = True
            i += 1
            continue
        if args[i] in ('--negative', '-neg') and i + 1 < len(args):
            negative_prompt = args[i + 1]
            i += 2
            continue
        if args[i] in ('--seed',) and i + 1 < len(args):
            try:
                seed = max(int(args[i + 1]), 1)
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--steps',) and i + 1 < len(args):
            try:
                steps = min(max(int(args[i + 1]), 1), 100)
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--cfg-scale', '--cfg') and i + 1 < len(args):
            try:
                cfg_scale = min(max(float(args[i + 1]), 1.0), 30.0)
                i += 2
                continue
            except ValueError:
                pass
        clean_args.append(args[i])
        i += 1
    prompt = ' '.join(clean_args)
    attach = Path('/var/minis/attachments')
    attach.mkdir(exist_ok=True)
    if describe_path:
        dp = Path(describe_path)
        if not dp.exists():
            print(f'  file not found: {describe_path}')
            return
        from PIL import Image as PILImage

        img = PILImage.open(dp)
        w, h = img.size
        fmt = img.format or 'PNG'
        kb = dp.stat().st_size // 1024
        # Extract dominant colors
        try:
            small = img.resize((50, 50)).convert('RGB')
            pixels = list(small.getdata())
            buckets = {}
            for r, g, b in pixels:
                key = (r // 64, g // 64, b // 64)
                buckets[key] = buckets.get(key, 0) + 1
            top = sorted(buckets.items(), key=lambda x: -x[1])[:5]
            colors = [f'#{r * 64 + 32:02x}{g * 64 + 32:02x}{b * 64 + 32:02x}' for (r, g, b), _ in top]
        except:
            colors = ['unknown']
        # Build prompt for LLM
        file_desc = f'File: {dp.name} ({kb}KB, {fmt}, {w}x{h})\nDominant colors: {", ".join(colors)}'
        llm_prompt = f'Describe this image in detail and generate an optimized English prompt for AI image generation. Image info:\n{file_desc}\n\nOutput: first a brief description of what the image likely contains, then an optimized prompt starting with "Prompt:". Include style, composition, lighting, colors, mood, quality markers.'
        print(f'  reading {dp.name} ({kb}KB, {fmt}, {w}x{h})')
        print('  asking LLM to describe and generate prompt...')
        result = llm_enhance_prompt(llm_prompt)
        if result:
            # Extract prompt if present
            if 'Prompt:' in result:
                prompt = result.split('Prompt:', 1)[1].strip()
                print(f'  extracted prompt ({len(prompt)} chars)')
            print('\n  === LLM Analysis ===')
            print(result[:500])
            if '...' in result[:500]:
                print('...')
        else:
            print('  LLM description failed')
        if not prompt.strip():
            return
    if image_path:
        ip = Path(image_path)
        if ip.exists():
            print(f'  🖼️ 参考图: {ip.name} ({ip.stat().st_size // 1024}KB)')
            if image_strength != 0.8:
                print(f'  ⚡ 强度: {image_strength}')
        else:
            print(f'  ⚠️ 图片不存在: {image_path}')
    if project_dir:
        proj = safe_project_path(project_dir)
        (proj / 'outputs').mkdir(exist_ok=True)

    # --process: 本地图片处理 (检查 clean_args 而不是 prompt)
    proc_idx = -1
    for idx, a in enumerate(clean_args):
        if a == '--process':
            proc_idx = idx
            break
    if proc_idx >= 0 and proc_idx + 1 < len(clean_args):
        src = clean_args[proc_idx + 1]
        sp = Path(src)
        if not sp.exists():
            print(f'  file not found: {src}')
            return
        from PIL import Image, ImageDraw, ImageFont
        from PIL import ImageFilter as IF

        img = Image.open(sp)
        action = clean_args[proc_idx + 2] if proc_idx + 2 < len(clean_args) else 'resize'
        rest = clean_args[proc_idx + 3 :]

        if action == 'resize':
            w = int(rest[0]) if rest and rest[0].lstrip('-').isdigit() else 800
            h = int(rest[1]) if len(rest) > 1 and rest[1].lstrip('-').isdigit() else 600
            img.thumbnail((w, h), Image.LANCZOS)
            out = attach / f'proc-resize-{sp.stem}.png'
            img.save(out)
            print(f'  resized to {w}x{h}: {out.name}')
            print(f'  ![proc]({minis_url(out)})')
            return
        elif action == 'filter':
            ft = rest[0] if rest else 'blur'
            fm = {
                'blur': IF.BLUR,
                'contour': IF.CONTOUR,
                'detail': IF.DETAIL,
                'emboss': IF.EMBOSS,
                'sharpen': IF.SHARPEN,
            }
            if ft not in fm:
                print(f'  filters: {",".join(fm.keys())}')
                return
            img = img.filter(fm[ft])
            out = attach / f'proc-{ft}-{sp.stem}.png'
            img.save(out)
            print(f'  filter {ft}: {out.name}')
            print(f'  ![proc]({minis_url(out)})')
            return
        elif action == 'text':
            txt = ' '.join(rest) or 'Hi'
            draw = ImageDraw.Draw(img)
            try:
                f = ImageFont.truetype('/system/fonts/DroidSansFallback.ttf', 48)
            except:
                f = ImageFont.load_default()
            b = draw.textbbox((0, 0), txt, font=f)
            draw.text(((img.width - (b[2] - b[0])) // 2, (img.height - (b[3] - b[1])) // 2), txt, font=f, fill='white')
            out = attach / f'proc-text-{sp.stem}.png'
            img.save(out)
            print(f'  text overlay: {out.name}')
            print(f'  ![proc]({minis_url(out)})')
            return
        else:
            print(f'  unknown action: {action}, use: resize/filter/text')
            return

    # --from-file: 从文件读取多个 prompt，一行一条
    if from_file:
        fp = Path(from_file)
        if not fp.exists():
            print(f'  file not found: {from_file}')
            return
        file_prompts = [l.strip() for l in fp.read_text(encoding='utf-8', errors='ignore').splitlines() if l.strip()]
        if not file_prompts:
            print('  no prompts in file')
            return
        style_desc = None
        if style_name:
            sm = {
                'ghibli': 'Studio Ghibli style',
                'cyberpunk': 'cyberpunk style',
                'anime': 'anime style',
                'ink-wash': 'Chinese ink wash',
                'oil-painting': 'oil painting style',
                'pixel': 'pixel art',
                'vintage': 'vintage photograph',
                'cinematic': 'cinematic style',
                'steampunk': 'steampunk style',
                'ukiyo-e': 'ukiyo-e style',
                'sketch': 'pencil sketch',
            }
            style_desc = sm.get(style_name)
            if style_desc:
                file_prompts = [f'{p}, {style_desc}' for p in file_prompts]
                print(f'  style: {style_name}')
        print(f'  reading {len(file_prompts)} prompts from {fp.name}')
        slug_base = fp.stem[:40]
        results = []
        for idx, p in enumerate(file_prompts):
            label = f'{slug_base}-{idx + 1}'
            out_path = attach / f'{label}.png'
            print(f'  [{idx + 1}/{len(file_prompts)}] {label}...')
            path, err = gen_image(p, out_path, size, negative_prompt, model_name, quality, seed, steps, cfg_scale)
            if path:
                results.append((label, path))
                print(f'    OK ({path.stat().st_size // 1024}KB)')
            else:
                print(f'    FAIL: {err[:60]}')
            if project_dir and path:
                from shutil import copy2

                copy2(path, proj / 'outputs' / out_path.name)
        if results:
            print()
            for label, path in results:
                print(f'  ![label]({minis_url(path)})')
        print(f'done: {len(results)}/{len(file_prompts)}')
        return

    # --select N: 从项目 prompts.md 提取第 N 个 prompt
    if select_idx is not None:
        if not project_dir:
            print('  --select 需要 --project 指定项目目录')
            return
        prompts_text = extract_prompts(proj)
        if not prompts_text:
            print('  项目 prompts.md 中未找到 prompt 代码块')
            return
        if select_idx < 1 or select_idx > len(prompts_text):
            print(f'  索引 {select_idx} 超出范围 (1-{len(prompts_text)})')
            return
        prompt = prompts_text[select_idx - 1]
        slug = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', proj.name)[:40].strip('-') or 'project-prompt'
        print(f'  📄 从项目 {proj.name} 选择 prompt #{select_idx}: {prompt[:60]}...')
    # 只有 --project 时列出可用 prompt
    if project_dir and not prompt.strip() and select_idx is None:
        prompts_text = extract_prompts(proj)
        if not prompts_text:
            print('  项目 prompts.md 中未找到 prompt 代码块')
            return
        print(f'  项目 {proj.name} 有 {len(prompts_text)} 个 prompt:')
        for n, pr in enumerate(prompts_text, 1):
            s = pr[:80].replace('\n', ' ')
            print(f'    #{n}: {s}...')
        print('  使用 --select N 选择其中一个出图')
        return

    def _enhance_local(pr):
        return llm_enhance_prompt(pr)

    has_chinese = any('\u4e00' <= c <= '\u9fff' for c in prompt)
    if not no_enhance and (has_chinese or force_enhance):
        reason = '检测到中文' if has_chinese else '--enhance 参数'
        print(f'📝 {reason}，使用 deepseek-v4-flash 扩写 prompt...')
        enhanced = _enhance_local(prompt)
        if enhanced:
            print(f'  ✨ 原始 ({len(prompt)}字): {prompt[:60]}')
            print(f'  ✨ 扩写 ({len(enhanced)}字): {enhanced[:80]}...')
            prompt = enhanced
        elif has_chinese:
            print('  ⚠️ 扩写失败，使用原始 prompt 出图。')
    # --style 注入风格关键词
    STYLE_MAP = {
        'ghibli': 'Studio Ghibli style, whimsical, soft pastel colors, magical atmosphere',
        'cyberpunk': 'cyberpunk style, neon lights, rain-slicked streets, high contrast, vibrant purple and blue',
        'watercolor': 'watercolor painting style, soft edges, flowing pigments, paper texture, artistic',
        'ink-wash': 'Chinese ink wash painting, minimalist, brush strokes, misty, traditional oriental aesthetic',
        'oil-painting': 'oil painting style, thick impasto, rich texture, classical painting, dramatic lighting',
        'pixel': 'pixel art style, retro 8-bit, blocky pixels, limited color palette, video game aesthetic',
        'anime': 'anime style, cel-shaded, vibrant colors, large eyes, clean linework, Japanese animation',
        'vintage': 'vintage photograph, sepia tones, film grain, retro color grading, nostalgic 1970s',
        'minimal': 'minimalist, clean composition, negative space, simple geometric, monochromatic, zen',
        'cinematic': 'cinematic, dramatic lighting, anamorphic lens flare, shallow depth of field, film grain',
        'dark-fantasy': 'dark fantasy, gothic, moody atmosphere, dramatic shadows, ethereal glow, epic',
        'steampunk': 'steampunk, brass and copper machinery, Victorian, gears and steam, industrial revolution',
        'ukiyo-e': 'ukiyo-e, Japanese woodblock print, bold outlines, flat color, traditional patterns',
        'sketch': 'pencil sketch, rough lines, cross-hatching, monochrome, paper texture, hand-drawn',
    }
    if style_name:
        style_desc = STYLE_MAP.get(style_name)
        if style_desc:
            print(f'  🎨 风格: {style_name}')
            prompt = f'{prompt}, {style_desc}'
        else:
            print(f'  ⚠️ 未知风格: {style_name}，可用: {", ".join(sorted(STYLE_MAP.keys()))}')
    slug = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', prompt)[:60].strip('-') or 'gen-image'
    results = []
    # 打印最终 prompt（出图前透明展示）
    print(f'  最终 prompt ({len(prompt)}字):')
    print(f'    {prompt[:120]}...' if len(prompt) > 120 else f'    {prompt}')
    if compare_styles:
        sm = {
            'ghibli': 'Studio Ghibli style',
            'cyberpunk': 'cyberpunk style',
            'anime': 'anime style',
            'ink-wash': 'Chinese ink wash',
            'oil-painting': 'oil painting',
            'pixel': 'pixel art',
            'vintage': 'vintage photo',
            'cinematic': 'cinematic',
            'steampunk': 'steampunk',
            'ukiyo-e': 'ukiyo-e',
            'sketch': 'sketch',
            'minimal': 'minimalist',
            'watercolor': 'watercolor',
            'dark-fantasy': 'dark fantasy',
        }
        print(f'🎨 对比模式: {len(compare_styles)} 种风格')
        orig_prompt = prompt
        results = []
        base_slug = slug
        for st in compare_styles:
            style_desc = sm.get(st)
            if not style_desc:
                print(f'  ⚠️ 未知风格: {st}')
                continue
            if dry_run:
                styled_prompt = f'{orig_prompt}, {style_desc}'
                print(f'  [{st}] prompt ({len(styled_prompt)}字): {styled_prompt[:80]}...')
                continue
            styled_prompt = f'{orig_prompt}, {style_desc}'
            out_path = attach / f'{base_slug}-{st}.png'
            print(f'  [{st}] 生成 {out_path.name}...')
            path, err = gen_image(
                styled_prompt,
                out_path,
                size,
                negative_prompt,
                model_name,
                quality,
                seed,
                steps,
                cfg_scale,
                image_path,
                image_strength,
            )
            if path:
                results.append((st, path))
                print(f'    OK ({path.stat().st_size // 1024}KB)')
                if project_dir:
                    from shutil import copy2

                    copy2(path, proj / 'outputs' / out_path.name)
            else:
                print(f'    FAIL: {err[:60]}')
        if results:
            print(f'\n=== 对比结果 ({len(results)} 张) ===')
            for st, path in results:
                print(f'  [{st}] ![对比]({minis_url(path)})')
        if dry_run:
            print(f'\n对比预览完成 ({len(compare_styles)} 种风格) — 移除以真实出图')
        else:
            print(f'\n对比完成: {len(results)}/{len(compare_styles)} 张')
        return
    if dry_run:
        print('  [--dry-run 模式，跳过 API 调用]')
        return
    for n in range(count):
        suffix = f'-v{n + 1}' if count > 1 else ''
        out_path = attach / f'{slug}{suffix}.png'
        print(f'🎨 生成 {out_path.name}...' + (f' ({n + 1}/{count})' if count > 1 else ''))
        path, err = gen_image(
            prompt,
            out_path,
            size,
            negative_prompt,
            model_name,
            quality,
            seed,
            steps,
            cfg_scale,
            image_path,
            image_strength,
        )
        if path:
            results.append(path)
            print(f'  ✅ {path.name} ({path.stat().st_size // 1024}KB)')
            if project_dir:
                from shutil import copy2

                proj = safe_project_path(project_dir)
                proj_path = proj / 'outputs' / out_path.name
                copy2(path, proj_path)
                print(f'  📦 已同步到项目: {proj_path}')
        else:
            print(f'  ❌ {err}')
            break
    if results:
        print()
        for path in results:
            print(f'  ![{slug}]({minis_url(path)})')


def gen_video(prompt, out_path, num_frames=17, frame_rate=12, width=512, height=512, model='agnes-video-v2.0'):
    """调用 Agnes 视频 API (异步任务)。返回 (path, error)。"""
    api_key = _load_agnes_key()
    if not api_key:
        return None, 'ANGES_API_KEY 未设置'
    import json
    import tempfile
    import time

    params = {
        'model': model,
        'prompt': prompt,
        'num_frames': num_frames,
        'frame_rate': frame_rate,
        'width': width,
        'height': height,
    }
    payload = json.dumps(params)
    tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    tmp.write(payload)
    tmp.close()
    try:
        # 步骤 1: 创建视频任务
        r = subprocess.run(
            [
                'curl',
                '-s',
                '-X',
                'POST',
                'https://apihub.agnes-ai.com/v1/videos',
                '-H',
                f'Authorization: Bearer {api_key}',
                '-H',
                'Content-Type: application/json',
                '-d',
                f'@{tmp.name}',
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if Path(tmp.name).exists():
            Path(tmp.name).unlink()
        if r.returncode != 0:
            return None, f'curl 返回 {r.returncode}'
        data = json.loads(r.stdout)
        if 'error' in data:
            return None, f'API 错误: {data["error"].get("message", "未知")}'
        # 视频 API 返回格式: {"id":"task_xxx","video_id":"video_xxx"} 在根层级
        task_id = data.get('id', '')
        if not task_id:
            task_data = data.get('data')
            if task_data and isinstance(task_data, list) and len(task_data) > 0:
                task_id = task_data[0].get('id', '')
        if not task_id:
            return None, f'无任务 ID, 响应: {r.stdout[:200]}'
        print(f'  task created: {task_id[:16]}...')
        # 步骤 2: 轮询任务状态
        max_polls = 60
        poll_interval = 3  # start at 3s, double after each poll
        for attempt in range(max_polls):
            time.sleep(poll_interval)
            if poll_interval < 15:
                poll_interval = min(poll_interval * 1.5, 15)
            r2 = subprocess.run(
                [
                    'curl',
                    '-s',
                    'https://apihub.agnes-ai.com/v1/videos/' + task_id,
                    '-H',
                    f'Authorization: Bearer {api_key}',
                ],
                capture_output=True,
                text=True,
                timeout=30,

)
            if r2.returncode != 0:
                continue
            d2 = json.loads(r2.stdout)
            # 尝试两种格式: data[0] 或根层级
            status = d2.get('status', '')
            video_url = d2.get('url', '')
            if not status:
                dd = d2.get('data', [{}])
                if isinstance(dd, list) and len(dd) > 0:
                    status = dd[0].get('status', 'unknown')
                    video_url = dd[0].get('url', '')
                elif isinstance(dd, dict):
                    status = dd.get('status', 'unknown')
                    video_url = dd.get('url', '')
            if not status or status == 'unknown':
                continue
            print(f'  poll {attempt + 1}: {status}' + (' -> url ok' if video_url else ''))
            if status == 'succeeded' and video_url:
                break
            if status in ('failed', 'error'):
                return None, f'任务失败: {d2.get("data", [{}])[0].get("error", "未知")}'
            if status == 'canceled':
                return None, '任务已取消'
            if attempt == max_polls - 1:
                return None, '轮询超时'
        if not video_url:
            return None, '无法获取视频 URL'
        dl = subprocess.run(['curl', '-s', '-o', str(out_path), video_url], capture_output=True, text=True, timeout=300)
        if dl.returncode == 0 and out_path.exists() and out_path.stat().st_size > 10000:
            return out_path, None
        return None, f'下载失败({out_path.stat().st_size}bytes)'
    except Exception as e:
        return None, f'视频生成异常: {e}'
    finally:
        if Path(tmp.name).exists():
            Path(tmp.name).unlink()


def cmd_exsearch(args):
    """搜索 external/INDEX.json — 快速查看 51 个外部 prompt 文件"""
    if args and args[0] in ('--help', '-h'):
        print('用法: omni.py exsearch <关键词> [--phase N] [--top N]')
        print('搜索 external 参考文件库 (51 个 agent prompt)。')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  exsearch "debug bug review"')
        print('  exsearch "security audit" --phase 4')
        print('  exsearch "design" --top 10')
        return
    idx_path = ROOT / 'external' / 'INDEX.json'
    if not idx_path.exists():
        print('INDEX.json not found, run build-index.py first')
        return
    idx = json.loads(idx_path.read_text(encoding='utf-8'))
    entries = idx.get('entries', [])

    # Parse --phase and --top
    filter_phase = None
    top_n = 8
    clean_args = []
    i = 0
    while i < len(args):
        if args[i] == '--phase' and i + 1 < len(args):
            filter_phase = int(args[i + 1])
            i += 2
            continue
        if args[i] == '--top' and i + 1 < len(args):
            top_n = min(max(int(args[i + 1]), 1), 25)
            i += 2
            continue
        clean_args.append(args[i])
        i += 1

    query = ' '.join(clean_args).lower()
    keywords = [w for w in query.split() if len(w) >= 2]

    if not keywords:
        # No query: show all files, optional phase filter
        phase_names = {1: '诊断', 2: '设计', 3: '编码', 4: '审核', 5: '验证', 6: '调试', 7: '优化', 8: '知识库'}
        shown = [e for e in entries if filter_phase is None or filter_phase in e.get('phases', [])]
        shown = shown[:top_n]
        print(f'📚 external 文件 ({len(entries)} 总)')
        if filter_phase:
            print(f'   筛选 Phase {filter_phase}-{phase_names.get(filter_phase, "")}: {len(shown)} 个')
        else:
            print(f'   显示 {len(shown)}/{len(entries)} 个 (不加参数搜索全部)')
        print()
        for e in shown:
            phases = ','.join(f'P{p}' for p in e['phases']) if e['phases'] else '未分类'
            size_kb = e['size'] // 1024
            kw = ' '.join(e.get('keywords', [])[:5])
            print(f'  [{phases:8s}] {e["file"]:50s} ({size_kb}KB)')
            print(f'          → {kw}')
            summary = e.get('summary', '')[:100]
            if summary:
                print(f'          {summary}')
            print()
        print('提示: omni.py search "<关键词>" 双路搜索知识库+external')
        return

    # Search with keywords
    scored = []
    for e in entries:
        haystack = (e['file'] + ' ' + ' '.join(e.get('keywords', [])) + ' ' + e.get('summary', '')).lower()
        score = sum(1 for kw in keywords if kw in haystack)
        if score > 0 and (filter_phase is None or filter_phase in e.get('phases', [])):
            scored.append((score, e))
    scored.sort(key=lambda x: -x[0])
    scored = scored[:top_n]

    if not scored:
        print(f'未找到匹配 "{query}" 的文件。')
        print('提示: 用 exsearch (不加参数) 浏览全部，或减小关键词范围。')
        return

    print(f'📚 external 搜索结果: {len(scored)} 个匹配 "{query}"')
    print()
    for score, e in scored:
        phases = ','.join(f'P{p}' for p in e['phases']) if e['phases'] else '未分类'
        size_kb = e['size'] // 1024
        print(f'  [{phases:8s}] {e["file"]:50s} (score:{score}, {size_kb}KB)')
        summary = e.get('summary', '')[:150]
        if summary:
            print(f'          {summary}')
        print()


def cmd_gen_video(args):
    """生成短视频 (Agnes video API)。"""
    if not args or args[0] in ('--help', '-h'):
        print('用法: omni.py gen-video <prompt> [选项]')
        print('选项:')
        print('  --count N         生成 N 段 (默认 1，最多 3)')
        print('  --duration S      时长秒数 (自动对齐到 8n+1 帧)')
        print('  --dry-run         只看最终 prompt，不调 API')
        print('  --model NAME       视频模型 (默认 agnes-video-v2.0)')
        print('  --frames N         帧数 (自动对齐到 8n+1: 9,17,25,33... 默认 17)')
        print('  --fps N            帧率 (默认 12)')
        print('  --size WxH         分辨率 (默认 512x512)')
        print('  视频参数: 约 1.4 秒 (17帧/12fps/512x512)')
        print('  --aspect W:H      快捷宽高比 (如 16:9, 1:1, 4:3)')
        print('  --project <目录>   同步输出到项目目录')
        print('  --enhance          扩写 prompt (中文自动增强)')
        print('  --from-file <路径>  从文件批量生成 (每行一个 prompt)')
        print('例:')
        print('  gen-video "A cat playing"')
        print('  gen-video "cyberpunk city rain" --count 2')
        print('  gen-video --from-file prompts.txt')
        print('  gen-video "一只奔跑的猫" --enhance')
        return
    count = 1
    duration = 2.0
    video_model = 'agnes-video-v2.0'
    video_frames = 17
    video_fps = 12
    video_width = 512
    video_height = 512
    dry_run = False
    from_file = None
    project_dir = None
    force_enhance_video = False
    clean_args = []
    i = 0
    while i < len(args):
        if args[i] in ('--count', '-n') and i + 1 < len(args):
            try:
                count = min(max(int(args[i + 1]), 1), 3)
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--size', '-s') and i + 1 < len(args):
            s = args[i + 1]
            if re.match(r'^\d+x\d+$', s):
                video_width, video_height = s.split('x')
                video_width = int(video_width)
                video_height = int(video_height)
            i += 2
            continue
        if args[i] in ('--model', '-m') and i + 1 < len(args):
            video_model = args[i + 1]
            i += 2
            continue
        if args[i] in ('--frames',) and i + 1 < len(args):
            try:
                video_frames = max(int(args[i + 1]), 9)
                video_frames = ((video_frames - 1) // 8) * 8 + 1
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--fps',) and i + 1 < len(args):
            try:
                video_fps = max(int(args[i + 1]), 1)
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--duration', '-d') and i + 1 < len(args):
            try:
                duration = max(float(args[i + 1]), 0.5)
                i += 2
                continue
            except ValueError:
                pass
        if args[i] in ('--from-file', '-f') and i + 1 < len(args):
            from_file = args[i + 1]
            i += 2
            continue
        if args[i] in ('--enhance', '-e'):
            force_enhance_video = True
            i += 1
            continue
        if args[i] in ('--aspect', '-a') and i + 1 < len(args):
            a = args[i + 1].lower()
            am = {
                '16:9': '1920x1080',
                '9:16': '1080x1920',
                '1:1': '1024x1024',
                '4:3': '1024x768',
                '3:2': '1200x800',
                '21:9': '2560x1080',
            }
            if a in am:
                ws, hs = am[a].split('x')
                video_width, video_height = int(ws) // 2, int(hs) // 2
                print(f'  aspect {a} -> {video_width}x{video_height}')
            else:
                print(f'  unknown aspect: {a}')
            i += 2
            continue
        if args[i] in ('--project', '-p') and i + 1 < len(args):
            try:
                project_dir = args[i + 1]
                proj = safe_project_path(project_dir)
                (proj / 'outputs').mkdir(parents=True, exist_ok=True)
            except:
                print(f'  invalid project: {project_dir}')
            i += 2
            continue
        if args[i] in ('--dry-run', '--show-prompt'):
            dry_run = True
            i += 1
            continue
        clean_args.append(args[i])
        i += 1
    prompt = ' '.join(clean_args)
    if video_frames != 24:
        num_frames = video_frames
    else:
        num_frames = int(duration * video_fps)
        num_frames = ((num_frames - 1) // 8) * 8 + 1  # 对齐到 8n+1 格式

    # --from-file: 读取多个 prompt 批量生成
    if from_file:
        fp = Path(from_file)
        if not fp.exists():
            print(f'  file not found: {from_file}')
            return
        all_prompts = [l.strip() for l in fp.read_text(encoding='utf-8', errors='ignore').splitlines() if l.strip()]
        if not all_prompts:
            print('  no prompts in file')
            return
        attach = Path('/var/minis/attachments')
        attach.mkdir(exist_ok=True)
        print(f'  reading {len(all_prompts)} prompts from {fp.name}')
        slug_base = fp.stem[:40]
        results = []
        for idx, pr in enumerate(all_prompts):
            label = f'{slug_base}-{idx + 1}'
            out_path = attach / f'{label}.mp4'
            print(f'  [{idx + 1}/{len(all_prompts)}] {label}...')
            if force_enhance_video and any('\u4e00' <= c <= '\u9fff' for c in pr):
                print('    enhancing...')
                enhanced = llm_enhance_prompt(pr)
                if enhanced:
                    pr = enhanced
            if dry_run:
                print(f'    prompt: {pr[:60]}...')
                results.append(out_path)
                continue
            path, err = gen_video(
                pr,
                out_path,
                num_frames=num_frames,
                frame_rate=video_fps,
                width=video_width,
                height=video_height,
                model=video_model,
            )
            if path:
                results.append(path)
                print(f'    OK ({path.stat().st_size // 1024}KB)')
                if project_dir:
                    from shutil import copy2

                    copy2(path, proj / 'outputs' / out_path.name)
                    print(f'    synced to {proj.name}')
            else:
                print(f'    FAIL: {err[:60]}')
        if results:
            print()
            for path in results:
                print(f'  ![vid]({minis_url(path)})')
        print(f'done: {len(results)}/{len(all_prompts)}')
        return

    attach = Path('/var/minis/attachments')
    attach.mkdir(exist_ok=True)

    # 增强处理 (非 from-file 路径)
    if force_enhance_video and any('\u4e00' <= c <= '\u9fff' for c in prompt):
        print('  enhancing prompt...')
        enhanced = llm_enhance_prompt(prompt)
        if enhanced:
            prompt = enhanced

    slug = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', prompt)[:40].strip('-') or 'gen-video'
    results = []
    for n in range(count):
        suffix = f'-v{n + 1}' if count > 1 else ''
        ext = '.mp4'
        out_path = attach / f'{slug}{suffix}{ext}'
        print(f'🎬 生成 {out_path.name}...' + (f' ({n + 1}/{count})' if count > 1 else ''))
        if dry_run:
            print(f'  最终 prompt ({len(prompt)}字): {prompt[:80]}...')
            print('  [--dry-run 模式，跳过 API 调用]')
            return
        path, err = gen_video(
            prompt,
            out_path,
            num_frames=video_frames,
            frame_rate=video_fps,
            width=video_width,
            height=video_height,
            model=video_model,
        )
        if path:
            results.append(path)
            sz = path.stat().st_size
            print(f'  ✅ {path.name} ({sz // 1024}KB)')
            if project_dir:
                from shutil import copy2

                copy2(path, proj / 'outputs' / out_path.name)
                print(f'  📦 已同步到项目: {proj.name}')
        else:
            print(f'  ❌ {err}')
            break
    if results:
        print()
        for path in results:
            print(f'  ![{slug}]({minis_url(path)})')


def llm_enhance_prompt(prompt_text):
    """调用 deepseek-v4-flash 扩写/增强 prompt。成功返回增强文本，否则返回 None。"""
    import json as _json
    import subprocess as _sp
    import tempfile

    sys_msg = 'You are a professional image prompt engineer. Enhance the input into a detailed English prompt for AI image generation, including style, lighting, mood, composition, colors, atmosphere. Reply ONLY with the enhanced prompt, no quotes, no markdown, no explanation.'
    payload = _json.dumps(
        {'messages': [{'role': 'system', 'content': sys_msg}, {'role': 'user', 'content': prompt_text}]}
    )
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    f.write(payload)
    f.close()
    try:
        r = _sp.run(
            ['minis-model-use', 'run', '--model', 'deepseek-v4-flash', '--input', f.name],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if r.returncode == 0:
            d = _json.loads(r.stdout)
            e = d.get('text', '').strip()
            if e and len(e) > 30:
                return e
    finally:
        if Path(f.name).exists():
            Path(f.name).unlink()
    return None


def health_summary():
    r = sh('python3 healthcheck.py')
    text = r.stdout + r.stderr
    pct = re.search(r'健康度:\s+\d+/\d+\s+\((\d+)%\)', text)
    return int(pct.group(1)) if pct else None, text


def scan_summary():
    r = sh('python3 capability-scanner.py --json')
    if r.returncode != 0:
        return {}
    return json.loads(r.stdout)


def cmd_dashboard():
    pct, health_text = health_summary()
    caps = scan_summary()
    idx = load_index()
    domains = load_domains()
    models = caps.get('models', [])
    skills = caps.get('skills', [])
    tools = caps.get('tools', {})
    projects_root = Path('/var/minis/workspace/omni-projects')
    project_dirs = [x for x in sorted(projects_root.iterdir()) if x.is_dir()] if projects_root.exists() else []
    project_rows = []
    for pr in project_dirs[:12]:
        try:
            st = project_status(pr)
            project_rows.append(
                f'<tr><td>{html.escape(st["name"])}</td><td>{html.escape(st["domain_name"])}</td><td>{"✅" if st["has_execution"] else "—"}</td><td>{"✅" if st["has_report"] else "—"}</td><td>{html.escape(st["next"])}</td></tr>'
            )
        except Exception:
            pass
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    color = '#4ec94e' if (pct or 0) >= 95 else '#f0a040' if (pct or 0) >= 80 else '#f05050'
    rows = []
    for p in range(1, 9):
        count = sum(1 for e in idx.get('entries', []) if p in e.get('phases', []))
        rows.append(f'<tr><td>P{p}</td><td>{html.escape(PHASES[p][0])}</td><td>{count}</td></tr>')
    domain_rows = []
    for d in domains:
        domain_rows.append(
            f'<tr><td>{html.escape(d.get("name", ""))}</td><td>{html.escape(d.get("id", ""))}</td><td>P{html.escape(str(d.get("default_phase", "?")))}</td><td>{html.escape(d.get("template", ""))}</td></tr>'
        )
    model_rows = []
    for m in models:
        model_rows.append(
            f'<tr><td>{html.escape(m.get("id", ""))}</td><td>{html.escape(",".join(m.get("modes", [])))}</td><td>{html.escape(str(m.get("window", "?")))}</td></tr>'
        )
    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Omni-Agent Dashboard</title><style>
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:#0b0d12;color:#d6deff;margin:0;padding:18px;line-height:1.45}}.wrap{{max-width:760px;margin:auto}}.card{{background:#151927;border:1px solid #242b40;border-radius:14px;padding:16px;margin:12px 0}}h1{{font-size:24px}}h2{{font-size:16px;color:#9db2ff}}.big{{font-size:42px;font-weight:800;color:{color}}}table{{width:100%;border-collapse:collapse}}td,th{{border-bottom:1px solid #252b3d;padding:8px;text-align:left;font-size:13px}}code,pre{{background:#0f1320;border-radius:8px;padding:10px;display:block;overflow:auto;color:#bde0ff}}.grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}}.num{{font-size:24px;font-weight:700;color:#fff}}.muted{{color:#7f89a8;font-size:12px}}
</style></head><body><div class="wrap"><h1>🌐 Omni-Agent Dashboard</h1><div class="muted">生成时间: {now}</div>
<div class="card"><h2>系统健康</h2><div class="big">{pct if pct is not None else '?'}%</div><pre>{html.escape(health_text[-1800:])}</pre></div>
<div class="grid"><div class="card"><div class="num">{len(models)}</div><div>可用模型</div></div><div class="card"><div class="num">{len(skills)}</div><div>技能</div></div><div class="card"><div class="num">{idx.get('total', 0)}</div><div>external 参考文件</div></div><div class="card"><div class="num">{len(domains)}</div><div>能力域模板</div></div><div class="card"><div class="num">{len(project_dirs)}</div><div>Omni 项目</div></div><div class="card"><div class="num">{sum(len(v) for v in tools.values() if isinstance(v, list))}</div><div>工具</div></div></div>
<div class="card"><h2>8 阶段资源覆盖</h2><table><tr><th>阶段</th><th>名称</th><th>参考文件数</th></tr>{''.join(rows)}</table></div>
<div class="card"><h2>能力域覆盖</h2><table><tr><th>域</th><th>ID</th><th>默认阶段</th><th>模板</th></tr>{''.join(domain_rows)}</table></div>
<div class="card"><h2>Omni 项目</h2><table><tr><th>项目</th><th>域</th><th>exec</th><th>report</th><th>下一步</th></tr>{''.join(project_rows)}</table></div>
<div class="card"><h2>模型</h2><table><tr><th>ID</th><th>能力</th><th>窗口</th></tr>{''.join(model_rows)}</table></div>
<div class="card"><h2>入口命令</h2><pre>python3 /var/minis/skills/cycle-agent/omni.py route "你的需求"
python3 /var/minis/skills/cycle-agent/omni.py search "关键词"
python3 /var/minis/skills/cycle-agent/omni.py dashboard</pre></div>
</div></body></html>"""
    DASHBOARD.write_text(page, encoding='utf-8')
    print(f'✅ 已生成 {DASHBOARD}')


def shell_quote(s):
    return "'" + s.replace("'", "'\\''") + "'"


def cmd_config(args):
    """查看系统配置状态"""
    if args and args[0] in ('--help', '-h'):
        print('用法: omni config [--fix]')
        print('显示系统配置总览: API Key / 模型 / 环境变量')
        print('  --fix  自动修复可修复的问题')
        return
    do_fix = args and args[0] == '--fix'

    print('=' * 50)
    print('  Omni-Agent 配置状态')
    print('=' * 50)

    # 1. 环境变量
    keys = [
        ('ANGES_API_KEY', '/var/minis/memory/env_agnes.sh'),
        ('VOLC_API_KEY', '/var/minis/memory/env_volc.sh'),
    ]
    print('\n🔑 API Keys:')
    for name, path in keys:
        fp = Path(path)
        if fp.exists():
            for line in fp.read_text(encoding='utf-8').splitlines():
                if 'export' in line and name in line:
                    val = line.split('=', 1)[-1].strip().strip("'").strip('"')
                    masked = val[:8] + '*' * (len(val) - 12) + val[-4:] if len(val) > 16 else '***'
                    print(f'  ✅ {name}: {masked}')
                    break
        else:
            print(f'  ❌ {name}: 未配置')

    # 2. 模型可用性
    print('\n🧠 LLM 模型:')
    try:
        r = subprocess.run(['minis-model-use', 'list'], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            import json as _json

            models = _json.loads(r.stdout).get('models', [])
            for m in models:
                ok = 'text_output' in m.get('modalities', []) or 'image_output' in m.get('modalities', [])
                icon = '✅' if ok else '⚠️'
                print(f'  {icon} {m["model_id"]}')
            if not models:
                print('  ⚠️  无可用模型')
    except:
        print('  ❌ 无法获取模型列表')

    # 3. 工具链
    print('\n🛠️  工具链:')
    tools = [
        ('ruff', 'ruff --version'),
        ('bandit', 'bandit --version 2>/dev/null | head -1'),
        ('mypy', 'mypy --version 2>/dev/null'),
        ('git', 'git --version'),
        ('python3', 'python3 --version'),
        ('Pillow', ''),
    ]
    for name, ver_cmd in tools:
        if name == 'Pillow':
            r2 = subprocess.run(
                ['python3', '-c', 'import PIL; print(PIL.__version__)'], capture_output=True, text=True, timeout=5
            )
        else:
            r2 = subprocess.run(ver_cmd.split(), capture_output=True, text=True, timeout=5)
        ver = r2.stdout.strip()[:40] if r2.returncode == 0 else '未安装'
        icon = '✅' if r2.returncode == 0 else '❌'
        print(f'  {icon} {name}: {ver}')

    # 4. Git 状态
    print('\n📦 Git:')
    r3 = subprocess.run(
        ['git', 'log', '--oneline'], cwd=str(Path('/var/minis')), capture_output=True, text=True, timeout=10
    )
    print(f'  提交: {len(r3.stdout.splitlines())} 次')
    r4 = subprocess.run(
        ['git', 'status', '--short'], cwd=str(Path('/var/minis')), capture_output=True, text=True, timeout=10
    )
    changes = len([l for l in r4.stdout.splitlines() if l.strip()])
    if changes:
        print(f'  未提交: {changes} 个文件')
    else:
        print('  工作区: 干净')

    # 5. 项目统计
    pp = Path('/var/minis/workspace/omni-projects')
    if pp.exists():
        projects = [p for p in pp.iterdir() if p.is_dir()]
        print(f'\n📋 项目: {len(projects)} 个')

    # 6. 磁盘
    r5 = subprocess.run(['df', '-h', '/'], capture_output=True, text=True, timeout=5)
    for line in r5.stdout.splitlines():
        if '/' in line and len(line) > 20:
            parts = line.split()
            pct = int(parts[4].replace('%', ''))
            print(f'💾 磁盘: {pct}% ({parts[2]}/{parts[1]})')
            if do_fix and pct >= 85:
                print(f'  🔧 磁盘使用率高 ({pct}%), 尝试清理...')
                subprocess.run(['rm', '-rf', '/var/minis/shared/backups/'], capture_output=True, timeout=30)
                for f in Path('/var/minis/attachments').glob('proc-*.png'):
                    f.unlink()
                print('  ✅ 已清理临时文件和备份')


def cmd_upgrade(args):
    """从 GitHub 拉取最新版本"""
    if args and args[0] in ('--help', '-h'):
        print('用法: omni upgrade [--check]')
        print('从 GitHub 拉取最新版本并合并。')
        print('  --check  仅检查更新，不实际拉取')
        return
    check_only = args and args[0] == '--check'

    print('📦 检查更新...')

    # 获取当前版本
    current = None
    v_file = Path('/var/minis/pyproject.toml')
    if v_file.exists():
        for line in v_file.read_text(encoding='utf-8').splitlines():
            if line.strip().startswith('version') and '=' in line:
                current = line.split('=')[-1].strip().strip('"').strip("'")

    if current:
        print(f'  当前: v{current}')

    # 获取远程版本
    r = subprocess.run(
        ['git', 'remote', 'get-url', 'origin'], cwd=str(Path('/var/minis')), capture_output=True, text=True, timeout=10
    )
    remote_url = r.stdout.strip()
    if not remote_url:
        print('  ⚠️  没有配置远程仓库')
        return False

    print(f'  远程: {remote_url}')
    print()

    # Fetch 最新代码
    print('  ⏳ 拉取最新代码...')
    fetch = subprocess.run(
        ['git', 'fetch', 'origin'], cwd=str(Path('/var/minis')), capture_output=True, text=True, timeout=30
    )
    if fetch.returncode != 0:
        print(f'  ❌ 拉取失败: {fetch.stderr[:200]}')
        return False

    # 检查本地是否有未提交变更
    status = subprocess.run(
        ['git', 'status', '--short'], cwd=str(Path('/var/minis')), capture_output=True, text=True, timeout=10
    )
    has_changes = bool(status.stdout.strip())

    # 查看远程比本地多几个提交
    log = subprocess.run(
        ['git', 'log', '--oneline', 'HEAD..origin/main', '--count'],
        cwd=str(Path('/var/minis')),
        capture_output=True,
        text=True,
        timeout=10,
    )
    behind = log.stdout.strip()
    if check_only:
        if behind and behind.isdigit() and int(behind) > 0:
            print(f'  📥 远程领先 {behind} 个提交, 运行 omni upgrade 更新')
        else:
            print('  ✅ 已是最新版本')
        return True
    if behind and behind.isdigit() and int(behind) > 0:
        print(f'  📥 远程领先 {behind} 个提交')

        if has_changes:
            print('  ⚠️  本地有未提交的修改，建议先提交或暂存')
            print('  → git stash 暂存, 然后重试 upgrade')
            print('  → 或手动: git pull --rebase origin main')
            return False

        print('  ⏳ 合并更新...')
        merge = subprocess.run(
            ['git', 'pull', '--rebase', 'origin', 'main'],
            cwd=str(Path('/var/minis')),
            capture_output=True,
            text=True,
            timeout=60,
        )
        if merge.returncode == 0:
            print('  ✅ 更新成功!')
            # 获取新版本号
            new_log = subprocess.run(
                ['git', 'log', '-1', '--oneline'],
                cwd=str(Path('/var/minis')),
                capture_output=True,
                text=True,
                timeout=5,
            )
            print(f'  📋 最新: {new_log.stdout.strip()}')
            return True
        else:
            print(f'  ❌ 更新失败: {merge.stderr[:200]}')
            return False
    else:
        print('  ✅ 已是最新版本')
        return True


def dispatch(cmd, args):
    """命令分发"""
    if cmd == 'help':
        cmd_help(args)
        return True
    if cmd == 'status':
        cmd_status_impl()
        return True
    elif cmd == 'scan':
        cmd_scan()
        return True
    elif cmd == 'search':
        cmd_search(args)
        return True
    elif cmd == 'phase':
        cmd_phase(args)
        return True
    elif cmd == 'route':
        cmd_route(args)
        return True
    elif cmd == 'dashboard':
        cmd_dashboard()
        return True
    elif cmd == 'run':
        cmd_run(args)
        return True
    elif cmd == 'inspect':
        cmd_inspect(args)
        return True
    elif cmd == 'domains':
        cmd_domains(args)
        return True
    elif cmd == 'template':
        cmd_template(args)
        return True
    elif cmd == 'scaffold':
        cmd_scaffold(args)
        return True
    elif cmd == 'exec':
        cmd_exec(args)
        return True
    elif cmd == 'projects':
        cmd_projects(args)
        return True
    elif cmd == 'generate':
        cmd_generate(args)
        return True
    elif cmd == 'gen-image':
        cmd_gen_image(args)
        return True
    elif cmd in ('gen-video', 'genvideo'):
        cmd_gen_video(args)
        return True
    elif cmd == 'exsearch':
        cmd_exsearch(args)
        return True
    elif cmd in ('cu', 'computer-use'):
        subprocess.run([sys.executable, str(ROOT / 'computer_use.py'), *args])
        return True
    elif cmd == 'mcp':
        subprocess.run([sys.executable, str(ROOT / 'mcp_server.py'), *args])
        return True
    elif cmd == 'config':
        cmd_config(args)
        return True
    elif cmd == 'upgrade':
        cmd_upgrade(args)
        return True
    elif cmd == 'tool':
        subprocess.run([sys.executable, str(ROOT / 'tool.py'), *args])
        return True
    elif cmd == 'dev':
        subprocess.run([sys.executable, str(ROOT / 'dev.py'), *args])
        return True
    elif cmd == 'run-loop':
        subprocess.run([sys.executable, str(ROOT / 'loop_engine.py'), *args])
        return True
    elif cmd == 'team':
        subprocess.run([sys.executable, str(ROOT / 'team_engine.py'), *args])
    elif cmd == 'team-dashboard':
        import subprocess
        p = subprocess.Popen([sys.executable, str(ROOT / 'team_dashboard.py')])
        import time, webbrowser; time.sleep(1)
        port = 8765
        print(f'📊 面板已启动: http://localhost:{port}')
        print(f'   按 Ctrl+C 停止')
        try: p.wait()
        except KeyboardInterrupt: p.terminate()
        return True
    elif cmd == 'doctor':
        subprocess.run([sys.executable, str(ROOT / 'dev.py'), 'check'])
        return True
    elif cmd == 'shell':
        subprocess.run([sys.executable, str(ROOT / 'shell.py'), *args])
        return True
    return False


def llm_route(query):
    """用 LLM 判断用户意图，返回 (command, args_list) 或 None"""
    import json as _json
    import tempfile

    sys_msg = """You are a CLI router for Omni-Agent. Map the user's request to the BEST matching command and arguments.
Available commands:
- status - system health check
- scan - capability scan
- search <query> - search knowledge base
- route <query> - analyze which phase/domain fits the request
- run <query> - generate execution plan
- phase <N> - show phase assets (1-8)
- inspect <dir> [-t python|web|generic] - code review
- domains [query] - list or match domains
- template <domain|query> - show domain template
- scaffold <domain> <name> - create project workspace
- exec <dir> - execute/advance a scaffold project
- projects [--json|--stats] - project overview (for stats/completion queries use --stats)
- generate <dir> [A|B|C|shot-N|all] -- generate images/video for project
- gen-image <prompt> [--style --count --size --aspect] - generate image
- gen-video <prompt> -- generate video
- exsearch <query> [--phase N] - search external files
- cu <instruction> or cu screen/tap/type/key - device control
- dashboard - generate HTML dashboard

Reply ONLY with a JSON: {"cmd":"command_name","args":["arg1","arg2",...]}
Use the minimal args needed. For gen-image tasks, extract the prompt. For Chinese input, still route to gen-image/gen-video. If unsure, use route as default."""
    payload = _json.dumps({'messages': [{'role': 'system', 'content': sys_msg}, {'role': 'user', 'content': query}]})
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    f.write(payload)
    f.close()
    try:
        r = subprocess.run(
            ['minis-model-use', 'run', '--model', 'deepseek-v4-flash', '--input', f.name],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if r.returncode == 0:
            d = _json.loads(r.stdout)
            txt = d.get('text', '').strip()
            import re as _re

            m = _re.search(r'\{.*?\}', txt, _re.DOTALL)
            if m:
                result = _json.loads(m.group(0))
                cmd = result.get('cmd', 'route')
                args_list = result.get('args', [])
                return cmd, args_list
    finally:
        if Path(f.name).exists():
            Path(f.name).unlink()
    return 'route', [query]


def cmd_help(args):
    """显示命令帮助或详细用法"""
    if not args:
        print(__doc__)
        return

    topic = args[0]

    # 直接调用对应命令的 --help
    dispatch_map = [
        'gen-image',
        'gen-video',
        'generate',
        'scaffold',
        'exec',
        'projects',
        'inspect',
        'search',
        'exsearch',
        'route',
        'run',
        'domains',
        'template',
        'phase',
        'dashboard',
        'status',
        'scan',
        'cu',
        'tool',
        'dev',
        'mcp',
        'shell',
    ]

    if topic in dispatch_map:
        dispatch(topic, ['--help'])
        return

    # 分类显示
    if topic in ('all', 'list'):
        print('🎨 生图/视频')
        print('  gen-image <prompt>    一键生图 (23参数/14风格/扩写/重试)')
        print('  gen-video <prompt>    生成短视频')
        print('  generate <目录>       项目内出图/视频')
        print()
        print('📋 项目工作区')
        print('  scaffold <域> <名>    创建项目')
        print('  exec <目录>           执行/推进项目')
        print('  projects [--json]     项目总览')
        print('  inspect <目录>        代码审查')
        print()
        print('🔍 检索/规划')
        print('  search <关键词>       双路搜索')
        print('  exsearch <关键词>     外部文件搜索')
        print('  route <需求>          路由需求')
        print('  run <需求>            执行计划')
        print('  domains [需求]        能力域')
        print('  template <域>         打印模板')
        print('  phase <1-8>           阶段资产')
        print()
        print('📱 设备控制')
        print('  cu <指令>             手机控制')
        print('  tool <工具>           系统工具')
        print()
        print('🔧 开发')
        print('  dev <命令>            开发工具链 (21子命令)')
        print('  run-loop <目标>        单Agent自循环审计/修复')
        print('  team <目标>            多Agent团队协作(GSD+5维审计)')
        print('  mcp [--port]           MCP 服务器')
        print('  shell                 交互模式')
        print()
        print('🖥️ 系统')
        print('  status                系统体检')
        print('  scan                  能力扫描')
        print('  dashboard             仪表盘')
        return

    print(f'未知命令: {topic}')
    print('可用: all / ' + ' / '.join(dispatch_map))


def main():
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        args = sys.argv[2:]
        if dispatch(cmd, args):
            return

    # 没有命令 / 命令不匹配 → 自然语言路由
    query = ' '.join(sys.argv[1:]) if len(sys.argv) > 1 else ''
    if not query:
        print(__doc__)
        return

    # 常见中文意图快速匹配 (不经过 LLM，更快更省)
    quick = [
        (['状态', '体检', '健康', '系统', '有没有问题'], 'status', lambda q: []),
        (['项目', '总览', '进展', '完成度', '统计', '怎么样', '完成'], 'projects', lambda q: ['--stats']),
        (
            ['搜索', '查一下', '找一下', '资料', '信息', '搜一下'],
            'search',
            lambda q: (
                [q.replace('搜一下', '').replace('搜索', '').replace('查一下', '').replace('找', '').strip()]
                if not any(x in q for x in ['debug', 'bug', '安全', '漏洞', '设计'])
                else None
            ),
        ),
        (
            ['设计', '海报', 'logo', 'banner', '图片', '出图', '画一张', '画'],
            'gen-image',
            lambda q: [t for t in re.sub(r'^(画一张|画|设计)\s*', '', q).strip().split() if t],
        ),
        (['视频', '短视频', '影片', '短片'], 'gen-video', lambda q: []),
        (['模板', '能力域', 'domain', '能力'], 'domains', lambda q: []),
        (['审查', '代码', 'inspect', '审计', '安全', '漏洞'], 'inspect', lambda q: ['/var/minis/skills/cycle-agent']),
        (['仪表盘', 'dashboard', '面板'], 'dashboard', lambda q: []),
        (['帮助', '命令', '用法', '说明', 'help'], 'help', lambda q: []),
    ]
    for keywords, cmd_name, arg_fn in quick:
        if any(kw in query for kw in keywords):
            args = arg_fn(query)
            if args is None:
                break
            print(f'🤔 "{query}" → {cmd_name}')
            dispatch(cmd_name, args)
            return

    # 走 LLM 路由
    print(f'🤔 理解意图: "{query}"')
    cmd, args_list = llm_route(query)
    print(f'➡️  执行: {cmd} {" ".join(args_list)}')
    print()
    dispatch(cmd, args_list)


if __name__ == '__main__':
    main()
