#!/usr/bin/env python3
"""代码复杂度检查 — 被 review_bot 调用"""
import ast, json, sys
from pathlib import Path

def check(path):
    issues = []
    code = Path(path).read_text()
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [{'type': 'syntax', 'file': path, 'detail': str(e)}]
    
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # 函数太长
            if len(node.body) > 50:
                issues.append({'type': 'long_func', 'file': path, 'name': node.name, 
                             'line': node.lineno, 'detail': f'{len(node.body)} 行 (>50)'})
            # 嵌套太深
            depth = _max_nest(node.body, 0)
            if depth > 5:
                issues.append({'type': 'deep_nest', 'file': path, 'name': node.name,
                             'line': node.lineno, 'detail': f'{depth} 层 (>5)'})
    
    return issues

def _max_nest(body, depth):
    max_d = depth
    for s in body:
        children = []
        if isinstance(s, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
            children = s.body
            if hasattr(s, 'orelse') and s.orelse:
                children = children + s.orelse
        elif isinstance(s, ast.FunctionDef):
            continue  # 内部函数单独算
        if children:
            d = _max_nest(children, depth + 1)
            if d > max_d: max_d = d
    return max_d

if __name__ == '__main__':
    issues = check(sys.argv[1])
    print(json.dumps(issues))
