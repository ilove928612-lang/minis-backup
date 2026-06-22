#!/usr/bin/env python3
"""知识库查找 — 根据关键词快速检索相关内容。"""
import re, sys
from pathlib import Path

KB = Path('/var/minis/shared/knowledge-base')

def search(keywords: list[str]):
    results = []
    for md_file in sorted(KB.rglob('*.md')):
        text = md_file.read_text(encoding='utf-8')
        text_lower = text.lower()
        # 计算匹配数
        match_count = sum(1 for kw in keywords if kw.lower() in text_lower)
        if match_count == 0:
            continue
        # 提取标题
        title = ''
        for line in text.splitlines():
            if line.startswith('# '):
                title = line[2:].strip()
                break
        if not title:
            title = str(md_file.relative_to(KB))
        # 找到匹配行及其上下文
        excerpts = []
        for i, line in enumerate(text.splitlines()):
            if any(kw.lower() in line.lower() for kw in keywords):
                start = max(0, i-1)
                end = min(len(text.splitlines()), i+2)
                excerpt_lines = text.splitlines()[start:end]
                excerpts.append('...' + ' '.join(e.strip() for e in excerpt_lines)[:120] + '...')
                if len(excerpts) >= 3:
                    break
        results.append({
            'match': match_count,
            'title': title,
            'path': str(md_file.relative_to(KB)),
            'excerpts': excerpts,
        })
    results.sort(key=lambda r: -r['match'])
    return results

if __name__ == '__main__':
    kw = sys.argv[1:] if len(sys.argv) > 1 else []
    if not kw:
        print('用法: python3 kb.py <关键词...>')
        print('例: python3 kb.py 前端 React 组件')
        sys.exit(1)
    results = search(kw)
    if not results:
        print(f'未找到与 "{' '.join(kw)}" 相关的知识')
        sys.exit(0)
    print(f'🔍 找到 {len(results)} 篇相关文档:\n')
    for r in results[:5]:
        print(f'  📄 {r["title"]}')
        print(f'     {r["path"]}')
        for e in r['excerpts'][:2]:
            print(f'     {e}')
        print()
