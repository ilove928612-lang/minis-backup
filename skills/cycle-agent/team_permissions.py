#!/usr/bin/env python3
"""
Team Permission Guard — 团队引擎 Bash 权限系统

独立模块，先测试通过再接入 team_engine。

目标：
- 按角色限制 bash 命令
- 阻止破坏性命令
- reviewer/security 默认只读
- coder 可写但仍禁止危险命令
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from pathlib import Path


@dataclass
class PermissionDecision:
    allowed: bool
    reason: str = ""
    category: str = ""  # allow | deny | ask


# 所有角色都禁止的危险模式
GLOBAL_DENY_PATTERNS = [
    r"\brm\s+-rf\s+/",
    r"\brm\s+-rf\s+\*",
    r"\bsudo\b",
    r"\bshutdown\b",
    r"\breboot\b",
    r"\bmkfs\b",
    r"\bdd\s+if=",
    r">\s*/dev/sd[a-z]",
    r"\bchmod\s+777\b",
    r"\bchown\s+-R\b\s+/",
]

# 只读角色允许的命令前缀
READ_ONLY_ALLOW_PREFIXES = [
    "pwd",
    "ls",
    "cat",
    "head",
    "tail",
    "wc",
    "grep",
    "find",
    "git status",
    "git diff",
    "git log",
    "git show",
    "ruff check",
    "bandit",
    "python3 -m unittest",
    "python -m unittest",
    "python3 -c",
]

# 测试角色允许写 tests/，但不允许改业务文件
TESTER_ALLOW_PREFIXES = READ_ONLY_ALLOW_PREFIXES + [
    "pytest",
    "python3 -m pytest",
    "coverage",
]

# 明确写操作前缀
WRITEY_PREFIXES = [
    "python3 -c",
    "python -c",
    "sed -i",
    "perl -pi",
    "tee",
    "touch",
    "mkdir",
    "mv",
    "cp",
    "rm",
    "ruff check --fix",
    "ruff format",
]


def normalize_command(command: str) -> str:
    """去掉多余空白和前置 cd 链，保留实际命令。"""
    cmd = " ".join(command.strip().split())
    # 允许 `cd path && actual`，权限判断 actual
    if "&&" in cmd:
        parts = [p.strip() for p in cmd.split("&&") if p.strip()]
        if parts and parts[0].startswith("cd ") and len(parts) > 1:
            cmd = " && ".join(parts[1:])
    return cmd


def starts_with_any(command: str, prefixes: list[str]) -> bool:
    c = normalize_command(command)
    return any(c == p or c.startswith(p + " ") or c.startswith(p + " &&") for p in prefixes)


def matches_any(command: str, patterns: list[str]) -> str | None:
    for pat in patterns:
        if re.search(pat, command):
            return pat
    return None


def targets_tests_only(command: str) -> bool:
    """粗略判断命令是否只影响 tests/。"""
    cmd = normalize_command(command)
    # 明确路径在 tests/ 下
    if " tests/" in f" {cmd} " or " ./tests/" in f" {cmd} ":
        return True
    # pytest/unittest 不写业务文件
    if starts_with_any(cmd, ["pytest", "python3 -m pytest", "python3 -m unittest", "python -m unittest"]):
        return True
    return False


def is_write_like(command: str) -> bool:
    cmd = normalize_command(command)
    # shell 重定向通常写文件，但允许 grep/cat 等内部管道不含 >
    if ">" in cmd or ">>" in cmd:
        return True
    return starts_with_any(cmd, WRITEY_PREFIXES)


def check_tool_permission(role: str, tool_name: str, tool_args: dict) -> PermissionDecision:
    """按角色判断 write_file/edit_file 等工具权限。"""
    if tool_name in ('write_file', 'edit_file'):
        if role in ('reviewer', 'security'):
            return PermissionDecision(False, f"{role} cannot write files via {tool_name}", "deny")
        if role == 'tester':
            path = tool_args.get('path', '')
            if not path or not any(p in path for p in ('test', 'tests/')):
                return PermissionDecision(False, f"tester can only write to tests/ via {tool_name}", "deny")
    if tool_name == 'read_file':
        if role in ('reviewer', 'security', 'tester'):
            return PermissionDecision(True, f"{role} can read files", "allow")
    return PermissionDecision(True, "", "allow")


def check_bash_permission(role: str, command: str) -> PermissionDecision:
    """按角色判断 bash 命令是否允许。"""
    raw = command.strip()
    cmd = normalize_command(raw)

    if not cmd:
        return PermissionDecision(False, "empty command", "deny")

    denied = matches_any(raw, GLOBAL_DENY_PATTERNS)
    if denied:
        return PermissionDecision(False, f"global deny pattern: {denied}", "deny")

    # coder: 允许大多数命令，但危险命令已被 GLOBAL_DENY 拦截
    if role in ("coder", "writer"):
        return PermissionDecision(True, "role has write permission", "allow")

    # reviewer/security: 只读
    if role in ("reviewer", "security"):
        if is_write_like(cmd):
            return PermissionDecision(False, f"{role} is read-only; write-like command blocked", "deny")
        if starts_with_any(cmd, READ_ONLY_ALLOW_PREFIXES):
            return PermissionDecision(True, f"{role} read-only command allowed", "allow")
        return PermissionDecision(False, f"{role} command not in read-only allowlist", "deny")

    # tester: 允许测试命令；写操作必须先判定，且只能限定 tests/
    if role == "tester":
        if is_write_like(cmd):
            if targets_tests_only(cmd):
                return PermissionDecision(True, "tester write limited to tests", "allow")
            return PermissionDecision(False, "tester cannot write outside tests/", "deny")
        if starts_with_any(cmd, TESTER_ALLOW_PREFIXES):
            return PermissionDecision(True, "tester command allowed", "allow")
        return PermissionDecision(False, "tester command not allowed", "deny")

    # 未知角色默认保守
    return PermissionDecision(False, f"unknown role: {role}", "deny")


if __name__ == "__main__":
    import sys
    role = sys.argv[1] if len(sys.argv) > 1 else "reviewer"
    cmd = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "pwd"
    d = check_bash_permission(role, cmd)
    print(f"allowed={d.allowed} category={d.category} reason={d.reason}")
