#!/usr/bin/env python3
"""
Omni-Agent 知识检索器 — 关键词匹配（如实命名，不假装语义搜索）
覆盖范围: knowledge/ + memory/ + external/INDEX.json
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

KB_ROOT = Path('/var/minis/knowledge')
MEMORY_DIR = Path('/var/minis/memory')
EXT_INDEX = Path('/var/minis/skills/cycle-agent/external/INDEX.json')


def estimate_tokens(text: str) -> int:
    chinese = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    other = len(text) - chinese
    return int(chinese / 1.5 + other / 4)


def search_external(query: str, max_results: int = 5) -> list:
    """搜索 external/INDEX.json — 按文件名/keywords/summary 命中"""
    if not EXT_INDEX.exists():
        return []
    try:
        idx = json.loads(EXT_INDEX.read_text(encoding='utf-8'))
    except Exception:
        return []

    keywords = [k.lower() for k in re.split(r'[\s,，。]+', query.lower()) if len(k) >= 2]
    if not keywords:
        return []

    results = []
    for entry in idx.get('entries', []):
        haystack = (entry['file'] + ' ' + ' '.join(entry.get('keywords', [])) + ' ' + entry.get('summary', '')).lower()
        score = sum(1 for kw in keywords if kw in haystack)
        if score > 0:
            results.append(
                {
                    'file': f'external/{entry["file"]}',
                    'score': score,
                    'snippet': entry.get('summary', '')[:200],
                    'phases': entry.get('phases', []),
                }
            )
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:max_results]


def search_keywords(query: str, max_results: int = 10) -> list:
    """关键词搜索知识库"""
    keywords = query.lower().split()
    results = []

    # 搜索知识图谱
    if KB_ROOT.exists():
        for md_file in KB_ROOT.rglob('*.md'):
            try:
                text = md_file.read_text(encoding='utf-8')[:5000]
                score = sum(1 for kw in keywords if kw in text.lower())
                if score > 0:
                    # 提取上下文
                    for kw in keywords:
                        idx = text.lower().find(kw)
                        if idx >= 0:
                            ctx = text[max(0, idx - 80) : idx + len(kw) + 80]
                            results.append(
                                {
                                    'file': str(md_file.relative_to(KB_ROOT)),
                                    'score': score,
                                    'snippet': ctx.strip()[:200],
                                    'size': len(text),
                                }
                            )
                            break
            except:
                pass

    # 搜索记忆
    if MEMORY_DIR.exists():
        for f in sorted(MEMORY_DIR.glob('*.md'), reverse=True)[:5]:
            try:
                text = f.read_text(encoding='utf-8')[:5000]
                score = sum(1 for kw in keywords if kw in text.lower())
                if score > 0:
                    results.append(
                        {
                            'file': f'memory/{f.name}',
                            'score': score + 1,  # 记忆权重 +
                            'snippet': text[:200],
                            'date': f.name.replace('.md', ''),
                        }
                    )
            except:
                pass

    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:max_results]


def search_semantic(query: str, max_results: int = 5) -> list:
    """语义搜索 — 用简单词向量匹配"""
    # 提取查询中的关键概念词
    concept_words = set()
    for word in query.lower().replace('，', ' ').replace('。', ' ').split():
        word = word.strip()
        if len(word) >= 2:
            concept_words.add(word)

    results = search_keywords(query, max_results * 3)

    # 按概念词覆盖排序
    for r in results:
        snippet = r.get('snippet', '').lower()
        r['concept_match'] = sum(1 for c in concept_words if c in snippet)

    results.sort(key=lambda x: (x['concept_match'], x['score']), reverse=True)
    return results[:max_results]


def add_knowledge(category: str, title: str, content: str):
    """向知识图谱添加新知识"""
    cat_dir = KB_ROOT / category
    cat_dir.mkdir(parents=True, exist_ok=True)

    slug = re.sub(r'[^\w\-]', '-', title.lower())[:60]
    filename = f'{datetime.now().strftime("%Y%m%d")}-{slug}.md'
    filepath = cat_dir / filename

    entry = f"""# {title}
> 添加于 {datetime.now().strftime('%Y-%m-%d %H:%M')}
> 分类: {category}

{content}

---
*自动录入 Omni-Agent 知识图谱*
"""
    filepath.write_text(entry, encoding='utf-8')

    # 更新索引
    index_path = KB_ROOT / 'index.md'
    if index_path.exists():
        idx_text = index_path.read_text(encoding='utf-8')
        link = f'  - [[{filename.replace(".md", "")}]] — {title}'
        if link not in idx_text:
            idx_text += f'\n{link}'
            index_path.write_text(idx_text, encoding='utf-8')

    print(f'✅ 已添加: {filepath}')
    return str(filepath)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法:')
        print('  python3 kb_retrieve.py search <query>')
        print('  python3 kb_retrieve.py add <category> <title> <content>')
        print('  python3 kb_retrieve.py stats')
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == 'search':
        query = ' '.join(sys.argv[2:]) if len(sys.argv) > 2 else ''
        if not query:
            print('请提供搜索关键词: kb_retrieve.py search <关键词>')
            sys.exit(0)
        results = search_semantic(query)
        ext_results = search_external(query)
        if results:
            print(f'🔍 知识库 ({len(results)} 个):')
            for r in results:
                print(f'\n📄 {r["file"]} (相关度: {r["score"]}/{r.get("concept_match", 0)})')
                print(f'   {r["snippet"]}')
        if ext_results:
            print(f'\n📚 external 参考资料 ({len(ext_results)} 个):')
            for r in ext_results:
                phases = ','.join(f'P{p}' for p in r['phases']) if r['phases'] else '?'
                print(f'\n📄 {r["file"]} [{phases}] (score:{r["score"]})')
                print(f'   {r["snippet"]}')
        if not results and not ext_results:
            print('未找到相关结果')

    elif cmd == 'add':
        if len(sys.argv) < 5:
            print('用法: kb_retrieve.py add <category> <title> <content>')
        else:
            add_knowledge(sys.argv[2], sys.argv[3], ' '.join(sys.argv[4:]))

    elif cmd == 'stats':
        total = 0
        if KB_ROOT.exists():
            for f in KB_ROOT.rglob('*.md'):
                total += 1
        print('📊 知识图谱统计:')
        print(f'  总条目: {total}')
        print(f'  根目录: {KB_ROOT}')
