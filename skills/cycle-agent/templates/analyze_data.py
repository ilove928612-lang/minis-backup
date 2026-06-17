#!/usr/bin/env python3
import argparse
import csv
import json
import re
from pathlib import Path
from collections import Counter

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ATTACH = Path('/var/minis/attachments')
OUT = Path('outputs')
OUT.mkdir(exist_ok=True)
ATTACH.mkdir(exist_ok=True)


def safe_name(text):
    text = re.sub(r'[^\w\u4e00-\u9fff-]+', '-', text).strip('-')
    return text[:60] or 'data-analysis'


def parse_number(value):
    if value is None:
        return None
    s = str(value).strip().replace(',', '')
    if s == '':
        return None
    try:
        return float(s)
    except ValueError:
        return None


def read_table(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in {'.csv', '.tsv'}:
        delimiter = '\t' if suffix == '.tsv' else ','
        with path.open('r', encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f, delimiter=delimiter))
    if suffix == '.json':
        data = json.loads(path.read_text(encoding='utf-8'))
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict):
            for v in data.values():
                if isinstance(v, list) and all(isinstance(x, dict) for x in v):
                    return v
    raise SystemExit(f'不支持或无法识别表格结构: {path}')


def profile(rows):
    columns = sorted({k for row in rows for k in row.keys()})
    missing = {c: 0 for c in columns}
    numeric = {}
    for c in columns:
        vals = [row.get(c, '') for row in rows]
        missing[c] = sum(1 for v in vals if str(v).strip() == '')
        nums = [parse_number(v) for v in vals]
        nums = [x for x in nums if x is not None]
        if nums and len(nums) >= max(1, len(rows) // 2):
            numeric[c] = {
                'count': len(nums),
                'min': min(nums),
                'max': max(nums),
                'sum': sum(nums),
                'mean': sum(nums) / len(nums),
            }
    duplicate_count = len(rows) - len({json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows})
    return {
        'rows': len(rows),
        'columns': columns,
        'column_count': len(columns),
        'missing': missing,
        'numeric': numeric,
        'duplicate_count': duplicate_count,
    }


def make_chart(rows, summary, input_path):
    numeric_cols = list(summary['numeric'].keys())
    if not rows or not numeric_cols:
        return None
    y_col = numeric_cols[0]
    x_col = next((c for c in summary['columns'] if c != y_col and c not in numeric_cols), None)
    labels = [str(row.get(x_col, i + 1)) if x_col else str(i + 1) for i, row in enumerate(rows)]
    values = [parse_number(row.get(y_col)) or 0 for row in rows]
    max_points = 30
    labels = labels[:max_points]
    values = values[:max_points]
    plt.figure(figsize=(10, 5))
    if len(values) <= 12:
        plt.bar(range(len(values)), values)
    else:
        plt.plot(range(len(values)), values, marker='o', linewidth=1.5)
    plt.xticks(range(len(labels)), labels, rotation=45, ha='right')
    plt.title(f'{y_col} by {x_col or "index"}')
    plt.ylabel(y_col)
    plt.tight_layout()
    out = ATTACH / f'{safe_name(input_path.stem)}-chart.png'
    plt.savefig(out, dpi=150)
    plt.close()
    return out


def write_outputs(input_path, rows, summary, chart):
    summary_path = OUT / 'summary.json'
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    report = []
    report.append('# 数据分析报告')
    report.append('')
    report.append('## 数据概况')
    report.append(f'- 文件: `{input_path}`')
    report.append(f'- 行数: {summary["rows"]}')
    report.append(f'- 列数: {summary["column_count"]}')
    report.append(f'- 重复行: {summary["duplicate_count"]}')
    report.append('')
    report.append('## 字段')
    for c in summary['columns']:
        miss = summary['missing'].get(c, 0)
        if c in summary['numeric']:
            n = summary['numeric'][c]
            report.append(f'- `{c}`: numeric, missing={miss}, min={n["min"]:.4g}, max={n["max"]:.4g}, mean={n["mean"]:.4g}, sum={n["sum"]:.4g}')
        else:
            report.append(f'- `{c}`: text/mixed, missing={miss}')
    report.append('')
    report.append('## 图表')
    if chart:
        report.append(f'![chart](minis://attachments/{chart.name})')
    else:
        report.append('未发现可绘制的数值列。')
    report.append('')
    report.append('## 初步结论')
    if summary['numeric']:
        for c, n in summary['numeric'].items():
            report.append(f'- `{c}` 合计 {n["sum"]:.4g}，均值 {n["mean"]:.4g}，范围 {n["min"]:.4g} - {n["max"]:.4g}。')
    else:
        report.append('- 暂无数值字段，建议补充指标列后再做统计分析。')
    report.append('')
    report.append('## 限制')
    report.append('- 这是自动基础分析，只做描述统计，不推断因果。')
    report_path = OUT / 'report.md'
    report_path.write_text('\n'.join(report) + '\n', encoding='utf-8')
    return summary_path, report_path


def main():
    parser = argparse.ArgumentParser(description='Omni data analysis v0.9')
    parser.add_argument('input', help='CSV/TSV/JSON path')
    args = parser.parse_args()
    input_path = Path(args.input).resolve()
    rows = read_table(input_path)
    if not rows:
        raise SystemExit('数据为空或未识别到记录。')
    summary = profile(rows)
    chart = make_chart(rows, summary, input_path)
    summary_path, report_path = write_outputs(input_path, rows, summary, chart)
    print(f'行数: {summary["rows"]}, 列数: {summary["column_count"]}')
    print(f'数值列: {", ".join(summary["numeric"].keys()) or "无"}')
    print(f'summary: {summary_path}')
    print(f'report: {report_path}')
    if chart:
        print(f'chart: {chart}')


if __name__ == '__main__':
    main()
