#!/usr/bin/env python3
"""
为 external/ 下所有 .md 生成一份轻量索引 INDEX.json
每条记录: file / phase / size / first_para / keywords
Agent 在用户提问时先 grep 这个 INDEX，再决定 file_read 哪个 md。
"""

import json
import re
from pathlib import Path

EXT = Path('/var/minis/skills/cycle-agent/external')

# 映射文件名前缀 → cycle 阶段（粗粒度，必要时手工调整）
PHASE_MAP = {
    # GSD agents
    'gsd-gsd-debugger': [1, 6],
    'gsd-gsd-debug-session-manager': [6],
    'gsd-gsd-pattern-mapper': [1],
    'gsd-gsd-codebase-mapper': [1, 2],
    'gsd-gsd-planner': [2],
    'gsd-gsd-roadmapper': [2],
    'gsd-gsd-project-researcher': [1, 2],
    'gsd-gsd-domain-researcher': [2],
    'gsd-gsd-phase-researcher': [2],
    'gsd-gsd-framework-selector': [2],
    'gsd-gsd-assumptions-analyzer': [2, 4],
    'gsd-gsd-plan-checker': [2, 4],
    'gsd-gsd-executor': [3],
    'gsd-gsd-code-fixer': [3, 6],
    'gsd-gsd-code-reviewer': [4],
    'gsd-gsd-security-auditor': [4],
    'gsd-gsd-ui-auditor': [4],
    'gsd-gsd-ui-checker': [4, 5],
    'gsd-gsd-ui-researcher': [2],
    'gsd-gsd-eval-auditor': [4, 5],
    'gsd-gsd-eval-planner': [5],
    'gsd-gsd-verifier': [5],
    'gsd-gsd-integration-checker': [5],
    'gsd-gsd-nyquist-auditor': [4, 5],
    'gsd-gsd-doc-classifier': [8],
    'gsd-gsd-doc-synthesizer': [8],
    'gsd-gsd-doc-verifier': [5, 8],
    'gsd-gsd-doc-writer': [8],
    'gsd-gsd-research-synthesizer': [8],
    'gsd-gsd-mempalace-curator': [8],
    'gsd-gsd-intel-updater': [8],
    'gsd-gsd-user-profiler': [1, 2],
    'gsd-gsd-advisor-researcher': [1],
    'gsd-gsd-ai-researcher': [2],
    # Lattice
    'lattice-bug-fix': [6],
    'lattice-code-forge': [3],
    'lattice-design-blueprint': [2],
    'lattice-design-first': [2],
    'lattice-learning-harvest': [8],
    'lattice-refactor': [7],
    'lattice-review': [4],
    'lattice-secure-coding': [3, 4],
    'lattice-test-quality': [5],
    # Ring
    'ring-ARCHITECTURE': [2],
    'ring-CLAUDE': [4],
    'ring-MANUAL': [2, 3],
    'ring-README': [2],
    # night-market
    'night-CONSTITUTION': [3, 6],
    'night-STEWARDSHIP': [8],
    'night-README': [2],
    'night-CHANGELOG': [8],
}


def first_para(text: str) -> str:
    # 跳过 frontmatter / 标题，取第一段非空文字
    lines = text.splitlines()
    paras = []
    cur = []
    in_fm = False
    for line in lines:
        if line.strip() == '---':
            in_fm = not in_fm
            continue
        if in_fm:
            continue
        if line.strip().startswith('#'):
            continue
        if line.strip():
            cur.append(line.strip())
        else:
            if cur:
                paras.append(' '.join(cur))
                cur = []
    if cur:
        paras.append(' '.join(cur))
    return (paras[0] if paras else '')[:240]


def extract_keywords(text: str, name: str) -> list:
    """从文件名 + 标题 + 高频词中提取关键词"""
    kws = set()
    # 文件名分词
    for tok in re.split(r'[-_]', name.replace('.md', '')):
        if len(tok) >= 3:
            kws.add(tok.lower())
    # 一级标题
    for m in re.findall(r'^#\s+(.+)$', text, re.MULTILINE)[:3]:
        for w in re.findall(r'[A-Za-z]{4,}', m):
            kws.add(w.lower())
    return sorted(kws)[:12]


def build_index():
    entries = []
    for md in sorted(EXT.glob('*.md')):
        if md.name == 'INTEGRATION-REPORT.md':
            continue
        text = md.read_text(encoding='utf-8', errors='ignore')
        stem = md.stem
        entries.append(
            {
                'file': md.name,
                'size': md.stat().st_size,
                'phases': PHASE_MAP.get(stem, []),
                'summary': first_para(text),
                'keywords': extract_keywords(text, md.name),
            }
        )

    out = {
        'generated_at': '2026-06-17',
        'total': len(entries),
        'phase_legend': {
            '1': '诊断',
            '2': '设计',
            '3': '编码',
            '4': '审核',
            '5': '验证',
            '6': '调试',
            '7': '优化',
            '8': '知识库',
        },
        'entries': entries,
    }

    out_path = EXT / 'INDEX.json'
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'✅ 已生成 {out_path} ({len(entries)} 条)')

    # 同时生成一份只看 phase + 文件 + summary 的轻量 markdown 给人读
    md_lines = ['# external/ 索引（按 cycle 阶段分组）\n', f'> {len(entries)} 个文件 / 自动生成 2026-06-17\n']
    by_phase = {}
    for e in entries:
        for p in e['phases'] or [0]:
            by_phase.setdefault(p, []).append(e)

    phase_names = {
        0: '未分类',
        1: '诊断',
        2: '设计',
        3: '编码',
        4: '审核',
        5: '验证',
        6: '调试',
        7: '优化',
        8: '知识库',
    }
    for p in sorted(by_phase):
        md_lines.append(f'\n## Phase {p} - {phase_names[p]}\n')
        for e in by_phase[p]:
            md_lines.append(f'- **{e["file"]}** ({e["size"] // 1024}KB) — {e["summary"][:120]}')

    (EXT / 'INDEX.md').write_text('\n'.join(md_lines), encoding='utf-8')
    print(f'✅ 已生成 {EXT}/INDEX.md')


if __name__ == '__main__':
    build_index()
