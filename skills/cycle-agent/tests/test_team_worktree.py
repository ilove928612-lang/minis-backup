import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from team_worktree import WorktreeManager


class WorktreeManagerTests(unittest.TestCase):
    """Worktree 测试。需要一个真实的 git 仓库。"""

    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = Path(tempfile.mkdtemp(prefix='wt_test_'))
        cls.repo = cls.tmp_dir / 'repo'
        cls.repo.mkdir(parents=True)
        subprocess.run(['git', 'init'], cwd=str(cls.repo), capture_output=True, timeout=15)
        subprocess.run(['git', 'config', 'user.email', 'test@test.com'], cwd=str(cls.repo), capture_output=True, timeout=15)
        subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=str(cls.repo), capture_output=True, timeout=15)
        # 初始提交
        (cls.repo / 'README.md').write_text('# Test\n')
        subprocess.run(['git', 'add', '-A'], cwd=str(cls.repo), capture_output=True, timeout=15)
        subprocess.run(['git', 'commit', '-m', 'init'], cwd=str(cls.repo), capture_output=True, timeout=15)
        cls.mgr = WorktreeManager(cls.repo)

    @classmethod
    def tearDownClass(cls):
        # 清理所有 worktree
        cls.mgr.cleanup_all()
        shutil.rmtree(cls.tmp_dir, ignore_errors=True)

    def test_create_worktree(self):
        wt = self.mgr.create('task_test_create')
        self.assertTrue(wt.active)
        self.assertTrue(wt.worktree_path.exists())
        self.assertEqual(wt.branch_name, 'team/task_test_create')
        # worktree 中有 README.md
        self.assertTrue((wt.worktree_path / 'README.md').exists())
        # 清理
        self.mgr.discard('task_test_create')

    def test_create_twice_returns_existing(self):
        wt1 = self.mgr.create('task_dup')
        wt2 = self.mgr.create('task_dup')
        self.assertTrue(wt2.active)
        self.assertEqual(wt1.worktree_path, wt2.worktree_path)
        self.mgr.discard('task_dup')

    def test_worktree_path(self):
        path = self.mgr.worktree_path('task_path_test')
        self.assertTrue(str(path).endswith('worktrees/task_path_test'))

    def test_branch_name_sanitizes(self):
        name = self.mgr.branch_name('task with spaces/and_slashes')
        # 格式 team/<sanitized>，sanitized 部分不应有空格或斜杠
        _, sanitized = name.split('/', 1)
        self.assertNotIn(' ', sanitized)
        self.assertNotIn('/', sanitized)
        self.assertEqual(sanitized, 'task_with_spaces_and_slashes')

    def test_discard_removes_path_and_branch(self):
        self.mgr.create('task_discard')
        wt_path = self.mgr.worktree_path('task_discard')
        self.assertTrue(wt_path.exists())
        self.mgr.discard('task_discard')
        self.assertFalse(wt_path.exists())

    def test_merge_back_with_no_changes(self):
        self.mgr.create('task_nochange')
        success, msg = self.mgr.merge_back('task_nochange')
        self.assertTrue(success)
        self.assertEqual(msg, '无改动，跳过合并')
        self.mgr.discard('task_nochange')

    def test_merge_back_with_changes(self):
        self.mgr.create('task_changes')
        wt_path = self.mgr.worktree_path('task_changes')
        (wt_path / 'new_file.md').write_text('hello\n')
        success, msg = self.mgr.merge_back('task_changes')
        self.assertTrue(success)
        self.assertIn('new_file.md', msg)
        # 主仓库应该有该文件
        self.assertTrue((self.repo / 'new_file.md').exists())
        # 清理
        self.mgr.discard('task_changes')
        # 清理主仓库改动
        (self.repo / 'new_file.md').unlink(missing_ok=True)
        subprocess.run(['git', 'add', '-A'], cwd=str(self.repo), capture_output=True, timeout=10)
        subprocess.run(['git', 'commit', '-m', 'cleanup test file'], cwd=str(self.repo), capture_output=True, timeout=10)

    def test_get_path_returns_none_for_nonexistent(self):
        path = self.mgr.get_path('nonexistent')
        self.assertIsNone(path)

    def test_get_path_returns_valid_path(self):
        self.mgr.create('task_getpath')
        path = self.mgr.get_path('task_getpath')
        self.assertIsNotNone(path)
        self.assertTrue(path.exists())
        self.mgr.discard('task_getpath')

    def test_list_active(self):
        self.mgr.create('task_list1')
        self.mgr.create('task_list2')
        active = self.mgr.list_active()
        task_ids = [wt.task_id for wt in active]
        self.assertIn('task_list1', task_ids)
        self.assertIn('task_list2', task_ids)
        self.mgr.discard('task_list1')
        self.mgr.discard('task_list2')

    def test_cleanup_all(self):
        self.mgr.create('task_clean1')
        self.mgr.create('task_clean2')
        count = self.mgr.cleanup_all()
        # cleanup_all 会清除所有活跃的
        self.assertGreaterEqual(count, 2)
        self.assertEqual(len(self.mgr.list_active()), 0)


if __name__ == '__main__':
    unittest.main()
