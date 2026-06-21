import json
import time
import unittest
from pathlib import Path
from dataclasses import asdict

from team_engine import Task, create_task, load_task, is_blocked, save_task, TASKS_DIR


class TaskDependencyTests(unittest.TestCase):
    def setUp(self):
        # 清空任务目录
        TASKS_DIR.mkdir(parents=True, exist_ok=True)
        for p in TASKS_DIR.glob('*.json'):
            p.unlink()

    def tearDown(self):
        for p in TASKS_DIR.glob('*.json'):
            p.unlink()

    def test_create_task_no_deps(self):
        t = create_task('独立任务', '无需依赖', task_type='code')
        self.assertIsNone(t.blocked_by)
        blocked, _ = is_blocked(t)
        self.assertFalse(blocked)

    def test_create_task_with_blocked_by(self):
        dep = create_task('前置任务', '先完成', task_type='code')
        t = create_task('后置任务', '等前置', task_type='code', blocked_by=[dep.id])
        self.assertEqual(t.blocked_by, [dep.id])
        blocked, blockers = is_blocked(t)
        self.assertTrue(blocked)
        self.assertIn(dep.id, blockers)

    def test_deps_satisfied_when_completed(self):
        dep = create_task('前置', '请先完成', task_type='code')
        t = create_task('后置', '依赖前置', task_type='code', blocked_by=[dep.id])
        blocked, _ = is_blocked(t)
        self.assertTrue(blocked)
        # 完成前置
        dep.status = 'completed'
        save_task(dep)
        blocked, _ = is_blocked(t)
        self.assertFalse(blocked)

    def test_missing_dep_id_still_counts_as_blocked(self):
        t = create_task('依赖不存在的任务', 'xxx', blocked_by=['nonexistent_id'])
        blocked, blockers = is_blocked(t)
        self.assertTrue(blocked)
        # 不存在的任务默认算未完成
        self.assertIn('nonexistent_id', blockers)

    def test_self_dependency_blocks(self):
        t = create_task('自己依赖自己', '不应该', blocked_by=['self'])
        t.id = 'self'
        save_task(t)
        blocked, blockers = is_blocked(t)
        self.assertTrue(blocked)
        self.assertIn('self', blockers)

    def test_multiple_deps_one_pending(self):
        dep1 = create_task('前置A', '', task_type='code')
        dep2 = create_task('前置B', '', task_type='code')
        t = create_task('后置', '', blocked_by=[dep1.id, dep2.id])
        # 完成一个
        dep1.status = 'completed'
        save_task(dep1)
        blocked, blockers = is_blocked(t)
        self.assertTrue(blocked)
        self.assertEqual(len(blockers), 1)
        # 完成第二个
        dep2.status = 'completed'
        save_task(dep2)
        blocked, _ = is_blocked(t)
        self.assertFalse(blocked)


if __name__ == '__main__':
    unittest.main()
