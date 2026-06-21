#!/usr/bin/env python3
"""
MutationLog — 团队引擎写入审计

独立模块，先测试通过再接入 team_engine。

目标：
- 记录谁在何时改了哪个文件
- diff 统计（行增/删）
- 任务 ID 与角色关联
- 责任链可追溯
"""

from __future__ import annotations

import datetime
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any


class MutationLog:
    """写入审计日志。线程安全不保证（单线程 Worker 模型）。"""

    def __init__(self, log_path: str | Path):
        self.path = Path(log_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text('[]\n', encoding='utf-8')

    def record(self,
               worker: str,
               role: str,
               task_id: str,
               tool: str,
               file_path: str | Path,
               content_before: str = '',
               content_after: str = '',
               allowed: bool = True,
               reason: str = '') -> dict[str, Any]:
        """记录一次写操作。自动计算 diff 统计。"""
        entry = {
            'ts': datetime.datetime.now().isoformat(),
            'worker': worker,
            'role': role,
            'task_id': task_id,
            'tool': tool,
            'file': str(file_path),
            'allowed': allowed,
            'reason': reason,
        }
        if content_before or content_after:
            entry['diff'] = self._diff_stats(content_before, content_after)
        entries = json.loads(self.path.read_text(encoding='utf-8'))
        entries.append(entry)
        self.path.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        return entry

    def record_denied(self,
                      worker: str,
                      role: str,
                      task_id: str,
                      tool: str,
                      file_path: str | Path,
                      reason: str) -> dict[str, Any]:
        """记录一次权限拒绝。不走 diff 计算。"""
        return self.record(
            worker=worker, role=role, task_id=task_id,
            tool=tool, file_path=file_path,
            allowed=False, reason=reason,
        )

    def _diff_stats(self, before: str, after: str) -> dict[str, int]:
        """计算改动行数。"""
        b_lines = before.count('\n')
        a_lines = after.count('\n')
        # 简单统计
        additions = 0
        deletions = 0
        b_parts = before.splitlines(True)
        a_parts = after.splitlines(True)
        # 如果两段相同
        if before == after:
            return {'additions': 0, 'deletions': 0, 'net': 0}
        # 用 git diff --stat style 估算
        b_set = set(b_parts)
        a_set = set(a_parts)
        # 新增行 = 在 after 但不在 before
        additions = len([l for l in a_parts if l not in b_set])
        # 删除行 = 在 before 但不在 after
        deletions = len([l for l in b_parts if l not in a_set])
        return {
            'additions': additions,
            'deletions': deletions,
            'net': additions - deletions,
        }

    def recent(self, n: int = 10) -> list[dict[str, Any]]:
        """最近 n 条记录（最新在前）。"""
        entries = json.loads(self.path.read_text(encoding='utf-8'))
        return entries[-n:][::-1]

    def by_worker(self, worker: str, n: int = 20) -> list[dict[str, Any]]:
        """按 Worker 筛选。"""
        entries = json.loads(self.path.read_text(encoding='utf-8'))
        filtered = [e for e in entries if e.get('worker') == worker]
        return filtered[-n:][::-1]

    def by_task(self, task_id: str) -> list[dict[str, Any]]:
        """按任务筛选。"""
        entries = json.loads(self.path.read_text(encoding='utf-8'))
        return [e for e in entries if e.get('task_id') == task_id]

    def clear(self):
        """清空日志（测试用/定期清理）。"""
        self.path.write_text('[]\n', encoding='utf-8')

    def count(self) -> int:
        """当前记录数。"""
        return len(json.loads(self.path.read_text(encoding='utf-8')))

    def export_json(self) -> str:
        """导出完整 JSON。"""
        return self.path.read_text(encoding='utf-8')
