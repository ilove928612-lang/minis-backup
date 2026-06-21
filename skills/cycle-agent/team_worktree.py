#!/usr/bin/env python3
"""
Team Worktree — 团队引擎 git worktree 隔离

独立模块，先测试通过再接入 team_engine。

每个 Worker 在独立 worktree 中工作：
- 创建: git worktree add
- 执行: 在 worktree 目录中操作
- 合并: 审计通过后 merge 回主分支
- 丢弃: 审计失败/任务完成时清理
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class WorktreeStatus:
    task_id: str
    worktree_path: Path
    branch_name: str
    active: bool = False
    merged: bool = False
    discarded: bool = False


class WorktreeManager:
    """管理团队引擎的 git worktree 生命周期。"""

    def __init__(self, repo_path: str | Path, base_branch: str = 'master'):
        self.repo = Path(repo_path).resolve()
        self.base_branch = base_branch
        self.worktrees_dir = self.repo / '.team' / 'worktrees'
        self.worktrees_dir.mkdir(parents=True, exist_ok=True)
        self._status_file = self.repo / '.team' / 'worktree_state.json'
        self._load_state()

    def _load_state(self):
        if self._status_file.exists():
            try:
                self._state: dict = json.loads(self._status_file.read_text())
            except (json.JSONDecodeError, IOError):
                self._state = {}
        else:
            self._state = {}

    def _save_state(self):
        self._status_file.parent.mkdir(parents=True, exist_ok=True)
        self._status_file.write_text(json.dumps(self._state, indent=2, ensure_ascii=False))

    def branch_name(self, task_id: str) -> str:
        """生成隔离分支名。"""
        sanitized = task_id.replace(' ', '_').replace('/', '_')
        return f'team/{sanitized}'

    def worktree_path(self, task_id: str) -> Path:
        """Worktree 目录路径。"""
        return self.worktrees_dir / task_id

    def create(self, task_id: str) -> WorktreeStatus:
        """创建任务的 git worktree。

        1. 从仓库当前状态创建新分支
        2. git worktree add 到隔离目录
        3. 记录状态
        """
        branch = self.branch_name(task_id)
        wt_path = self.worktree_path(task_id)

        if wt_path.exists():
            return WorktreeStatus(task_id, wt_path, branch, active=True)

        if not (self.repo / '.git').exists():
            raise RuntimeError(f'不是 git 仓库: {self.repo}')

        # 从当前 HEAD 创建新分支
        r = subprocess.run(
            ['git', 'branch', '--force', branch],
            capture_output=True, text=True, timeout=30, cwd=str(self.repo)
        )
        if r.returncode != 0:
            # 如果分支不存在，从 master 创建
            subprocess.run(
                ['git', 'branch', branch, self.base_branch],
                capture_output=True, text=True, timeout=30, cwd=str(self.repo)
            )

        # git worktree add
        r = subprocess.run(
            ['git', 'worktree', 'add', str(wt_path), branch],
            capture_output=True, text=True, timeout=30, cwd=str(self.repo)
        )
        if r.returncode != 0:
            if 'already exists' in r.stderr:
                return WorktreeStatus(task_id, wt_path, branch, active=True)
            raise RuntimeError(f'git worktree add 失败: {r.stderr}')

        self._state[task_id] = {
            'branch': branch,
            'path': str(wt_path),
            'created_at': time.time(),
        }
        self._save_state()
        return WorktreeStatus(task_id, wt_path, branch, active=True)

    def merge_back(self, task_id: str) -> tuple[bool, str]:
        """将 worktree 的改动合并回主分支。

        步骤：
        1. cd worktree → git add + commit
        2. cd 主仓库 → git merge team/<branch>
        3. 返回结果

        Returns:
            (success: bool, message: str)
        """
        wt_path = self.worktree_path(task_id)
        branch = self.branch_name(task_id)

        if not wt_path.exists():
            return False, f'worktree 不存在: {wt_path}'

        # worktree 内: add + commit
        r = subprocess.run(
            ['git', 'add', '-A'],
            capture_output=True, text=True, timeout=30, cwd=str(wt_path)
        )
        r2 = subprocess.run(
            ['git', 'diff', '--cached', '--stat'],
            capture_output=True, text=True, timeout=15, cwd=str(wt_path)
        )
        diff_stat = r2.stdout.strip()

        # 检查是否有改动
        r3 = subprocess.run(
            ['git', 'diff', '--cached', '--quiet'],
            capture_output=True, text=True, timeout=15, cwd=str(wt_path)
        )
        if r3.returncode == 0:
            return True, '无改动，跳过合并'

        # commit
        r4 = subprocess.run(
            ['git', 'commit', '-m', f'team: {task_id} worktree merge'],
            capture_output=True, text=True, timeout=30, cwd=str(wt_path)
        )
        if r4.returncode != 0:
            return False, f'commit 失败: {r4.stderr}'

        # 主仓库: merge
        r5 = subprocess.run(
            ['git', 'merge', branch, '--no-edit'],
            capture_output=True, text=True, timeout=30, cwd=str(self.repo)
        )
        if r5.returncode != 0:
            return False, f'merge 失败，需手动合并: {r5.stderr}'

        self._state[task_id]['merged_at'] = time.time()
        self._state[task_id]['diff_stat'] = diff_stat
        self._save_state()
        return True, diff_stat or '合并完成'

    def discard(self, task_id: str) -> bool:
        """丢弃 worktree。"""
        wt_path = self.worktree_path(task_id)
        branch = self.branch_name(task_id)

        # 先删除 worktree
        r = subprocess.run(
            ['git', 'worktree', 'remove', '--force', str(wt_path)],
            capture_output=True, text=True, timeout=30, cwd=str(self.repo)
        )
        if r.returncode != 0:
            # 如果 worktree 已经不存在了，直接清理目录
            if wt_path.exists():
                shutil.rmtree(wt_path, ignore_errors=True)

        # 清理目录残留
        if wt_path.exists():
            shutil.rmtree(wt_path, ignore_errors=True)

        # 删除分支
        subprocess.run(
            ['git', 'branch', '-D', branch],
            capture_output=True, text=True, timeout=15, cwd=str(self.repo)
        )

        self._state.pop(task_id, None)
        self._save_state()
        return True

    def list_active(self) -> list[WorktreeStatus]:
        """列出所有活跃 worktree。"""
        results = []
        for task_id, info in self._state.items():
            path = Path(info['path'])
            results.append(WorktreeStatus(
                task_id=task_id,
                worktree_path=path,
                branch_name=info['branch'],
                active=path.exists(),
            ))
        return results

    def cleanup_all(self) -> int:
        """清理所有 worktree（重启/异常恢复）。返回清理数。"""
        active = self.list_active()
        count = 0
        for wt in active:
            try:
                self.discard(wt.task_id)
                count += 1
            except Exception:
                pass
        return count

    def get_path(self, task_id: str) -> Optional[Path]:
        """获取任务的 worktree 路径。如果不存在返回 None。"""
        path = self.worktree_path(task_id)
        return path if path.exists() else None
