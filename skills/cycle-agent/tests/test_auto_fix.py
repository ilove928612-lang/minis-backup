import unittest
from pathlib import Path
from dataclasses import dataclass

from team_engine import (
    auto_fix_issues,
    extract_issues,
    StructuredIssue,
)


class AutoFixTests(unittest.TestCase):
    def setUp(self):
        # 创建一个模拟 task
        self.task = type('MockTask', (), {
            'id': 'task_auto_test',
            'title': '测试自动修复',
            'description': 'auto fix test',
            'task_type': 'code',
        })()

    def test_no_auto_fixable_issues(self):
        result = {
            'total_score': 75,
            'spec': {'score': 80, 'issues': []},
            'quality': {'score': 60, 'issues': [
                {'severity': 'critical', 'what': '缺少错误处理'},
            ]},
            'security': {'score': 100, 'issues': []},
            'technical': {'score': 70, 'issues': [
                {'severity': 'important', 'what': 'ruff 警告'},
            ]},
            'architecture': {'score': 85, 'issues': []},
        }
        fixed, msgs = auto_fix_issues(self.task, result, '/tmp')
        self.assertFalse(fixed)
        self.assertTrue(any('无' in m for m in msgs))

    def test_auto_fixable_ruff_returns_fix_msg(self):
        """auto_fixable ruff issues should attempt fix."""
        result = {
            'total_score': 65,
            'spec': {'score': 90, 'issues': []},
            'quality': {'score': 90, 'issues': []},
            'security': {'score': 100, 'issues': []},
            'technical': {'score': 40, 'issues': [
                {'severity': 'important', 'what': 'ruff 格式问题', 'auto_fixable': True},
            ]},
            'architecture': {'score': 85, 'issues': []},
        }
        fixed, msgs = auto_fix_issues(self.task, result, '/tmp')
        self.assertTrue(fixed)
        self.assertTrue(any('ruff' in m for m in msgs))


if __name__ == '__main__':
    unittest.main()
