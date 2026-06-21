#!/usr/bin/env python3
"""
TeamStats — 团队引擎成本与耗时统计

独立模块，先测试通过再接入。

每个 Worker 和每个 round 记录：
- LLM 调用次数、总耗时
- 任务耗时（从认领到提交/完成）
- 工具调用次数
- 重做次数
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


@dataclass
class WorkerStats:
    worker: str
    role: str
    task_id: str = ''
    llm_calls: int = 0
    tool_calls: int = 0
    total_time_ms: float = 0.0
    token_input: int = 0
    token_output: int = 0
    rework_count: int = 0
    start_ts: float = 0.0
    end_ts: float = 0.0
    status: str = ''  # pending | active | submitted | completed | failed


@dataclass
class TeamStatsSnapshot:
    """全局快照 — 一个 round 或一次 omni team 执行的统计。"""
    round_num: int = 0
    goal: str = ''
    total_llm_calls: int = 0
    total_tool_calls: int = 0
    total_time_ms: float = 0.0
    total_token_input: int = 0
    total_token_output: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0
    tasks_rework: int = 0
    workers: list[dict] = None
    start_ts: float = 0.0
    end_ts: float = 0.0

    def __post_init__(self):
        if self.workers is None:
            self.workers = []


class TeamStatsCollector:
    """统计收集器。持久化到 JSON 文件。"""

    def __init__(self, stats_dir: str | Path):
        self.dir = Path(stats_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._workers: dict[str, WorkerStats] = {}
        self._snapshots: list[TeamStatsSnapshot] = []
        self._start_ts = time.time()
        self._load()

    def _load(self):
        path = self.dir / 'current.json'
        if path.exists():
            try:
                data = json.loads(path.read_text())
                for w in data.get('workers', []):
                    ws = WorkerStats(**w)
                    self._workers[ws.worker] = ws
            except (json.JSONDecodeError, KeyError, TypeError):
                pass

    def _save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        path = self.dir / 'current.json'
        data = {
            'start_ts': self._start_ts,
            'workers': [asdict(w) for w in self._workers.values()],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2))

    def register_worker(self, name: str, role: str, task_id: str = ''):
        if name not in self._workers:
            self._workers[name] = WorkerStats(
                worker=name, role=role, task_id=task_id,
                start_ts=time.time(), status='pending',
            )
        else:
            self._workers[name].task_id = task_id
            self._workers[name].status = 'pending'
            self._workers[name].start_ts = time.time()
        self._save()

    def record_llm_call(self, worker: str, input_tokens: int = 0, output_tokens: int = 0, duration_ms: float = 0):
        if worker in self._workers:
            self._workers[worker].llm_calls += 1
            self._workers[worker].token_input += input_tokens
            self._workers[worker].token_output += output_tokens
            self._workers[worker].total_time_ms += duration_ms
            self._workers[worker].status = 'active'
            self._save()

    def record_tool_call(self, worker: str):
        if worker in self._workers:
            self._workers[worker].tool_calls += 1
            self._save()

    def record_status(self, worker: str, status: str):
        if worker in self._workers:
            self._workers[worker].status = status
            if status in ('submitted', 'completed', 'failed'):
                self._workers[worker].end_ts = time.time()
            self._save()

    def record_rework(self, worker: str):
        if worker in self._workers:
            self._workers[worker].rework_count += 1
            self._save()

    def worker_summary(self, worker: str) -> dict[str, Any] | None:
        if worker not in self._workers:
            return None
        w = self._workers[worker]
        elapsed = (w.end_ts - w.start_ts) if w.end_ts else (time.time() - w.start_ts)
        return {
            'worker': w.worker,
            'role': w.role,
            'task': w.task_id,
            'status': w.status,
            'llm_calls': w.llm_calls,
            'tool_calls': w.tool_calls,
            'elapsed_ms': round(elapsed * 1000),
            'elapsed_s': round(elapsed, 1),
            'token_input': w.token_input,
            'token_output': w.token_output,
            'rework_count': w.rework_count,
        }

    def all_worker_summaries(self) -> list[dict[str, Any]]:
        return [self.worker_summary(n) for n in self._workers]

    def snapshot(self, round_num: int = 0, goal: str = '') -> TeamStatsSnapshot:
        """生成当前快照。"""
        snap = TeamStatsSnapshot(
            round_num=round_num,
            goal=goal,
            start_ts=self._start_ts,
            end_ts=time.time(),
        )
        for name in self._workers:
            w = self._workers[name]
            snap.total_llm_calls += w.llm_calls
            snap.total_tool_calls += w.tool_calls
            snap.total_time_ms += w.total_time_ms
            snap.total_token_input += w.token_input
            snap.total_token_output += w.token_output
            if w.status == 'completed':
                snap.tasks_completed += 1
            elif w.status == 'failed':
                snap.tasks_failed += 1
            elif w.rework_count > 0:
                snap.tasks_rework += 1
            snap.workers.append(self.worker_summary(name))
        self._snapshots.append(snap)
        return snap

    def save_snapshot(self, snap: TeamStatsSnapshot | None = None):
        """保存快照到独立文件。"""
        if snap is None:
            snap = self.snapshot()
        self.dir.mkdir(parents=True, exist_ok=True)
        path = self.dir / f'snapshot_{int(time.time())}.json'
        path.write_text(json.dumps(asdict(snap), ensure_ascii=False, indent=2))
        return str(path)

    def clear(self):
        """清理当前统计数据（不影响已保存的快照）。"""
        self._workers.clear()
        self._start_ts = time.time()
        self._save()

    def format_report(self, snap: TeamStatsSnapshot | None = None) -> str:
        """生成人类可读的统计报告。"""
        if snap is None:
            snap = self.snapshot()
        elapsed = snap.end_ts - snap.start_ts
        parts = [
            f'📊 团队统计报告',
            f'',
            f'目标: {snap.goal or "(未指定)"}',
            f'轮次: {snap.round_num}',
            f'耗时: {elapsed:.0f}s ({elapsed/60:.1f}min)',
            f'',
            f'汇总:',
            f'  LLM 调用: {snap.total_llm_calls} 次',
            f'  工具调用: {snap.total_tool_calls} 次',
            f'  输入 tokens: {snap.total_token_input:,}',
            f'  输出 tokens: {snap.total_token_output:,}',
            f'  完成: {snap.tasks_completed}  失败: {snap.tasks_failed}  重做: {snap.tasks_rework}',
            f'',
            f'各 Worker 明细:',
        ]
        for w in snap.workers or []:
            parts.append(
                f'  [{w["worker"]}] {w["role"]} — '
                f'LLM:{w["llm_calls"]}次 工具:{w["tool_calls"]}次 '
                f'耗时:{w.get("elapsed_s", 0):.1f}s '
                f'T:{w["token_input"] + w["token_output"]:,}tokens '
                f'重做:{w["rework_count"]}次 '
                f'状态:{w["status"]}'
            )
        return '\n'.join(parts)


if __name__ == '__main__':
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'snapshot'
    c = TeamStatsCollector('/tmp/team_stats_test')
    if cmd == 'snapshot':
        c.register_worker('coder-a', 'coder', 'task_x')
        c.record_llm_call('coder-a', 500, 200, 1500)
        c.record_tool_call('coder-a')
        c.register_worker('coder-b', 'coder', 'task_y')
        c.record_status('coder-a', 'completed')
        c.record_status('coder-b', 'completed')
        snap = c.snapshot(round_num=3, goal='重构模块')
        print(c.format_report(snap))
