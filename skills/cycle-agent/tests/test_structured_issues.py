import json
import tempfile
import unittest
from pathlib import Path

from team_engine import (
    StructuredIssue,
    extract_issues,
    format_issues_for_worker,
    save_structured_issues,
    ISSUES_DIR,
)


class StructuredIssuesTests(unittest.TestCase):
    def setUp(self):
        self.audit_passed = {
            'total_score': 92,
            'spec': {'score': 88, 'issues': []},
            'quality': {'score': 95, 'issues': []},
            'security': {'score': 100, 'issues': []},
            'technical': {'score': 85, 'issues': []},
            'architecture': {'score': 90, 'issues': []},
        }
        self.audit_failed = {
            'total_score': 65,
            'spec': {'score': 55, 'issues': [
                {'severity': 'critical', 'what': '缺少错误处理', 'file': 'dev.py', 'line': 42},
                {'severity': 'important', 'what': '未实现限流逻辑', 'file': 'dev.py', 'line': 88, 'suggested_fix': '添加 rate limiter'},
            ]},
            'quality': {'score': 60, 'issues': [
                {'severity': 'critical', 'what': '重复代码', 'file': 'app.py', 'line': 15, 'auto_fixable': True},
            ]},
            'security': {'score': 70, 'issues': [
                {'severity': 'critical', 'what': '未做输入校验', 'file': 'api.py', 'line': 1},
            ]},
            'technical': {'score': 75, 'issues': [
                {'severity': 'important', 'what': 'ruff 警告', 'file': 'dev.py'},
            ]},
            'architecture': {'score': 85, 'issues': []},
        }

    def test_extract_empty_when_all_pass(self):
        issues = extract_issues(self.audit_passed)
        self.assertEqual(len(issues), 0)

    def test_extract_issues_from_failed_audit(self):
        issues = extract_issues(self.audit_failed)
        # spec: 2 + quality: 1 + security: 1 + technical: 1 = 5
        self.assertEqual(len(issues), 5)

    def test_issue_fields_correct(self):
        issues = extract_issues(self.audit_failed)
        spec_issue = [i for i in issues if i.dimension == 'spec'][0]
        self.assertEqual(spec_issue.dimension, 'spec')
        self.assertEqual(spec_issue.severity, 'critical')
        self.assertEqual(spec_issue.description, '缺少错误处理')
        self.assertEqual(spec_issue.file, 'dev.py')
        self.assertEqual(spec_issue.line, 42)
        self.assertFalse(spec_issue.auto_fixable)

    def test_auto_fixable_flag(self):
        issues = extract_issues(self.audit_failed)
        quality_issue = [i for i in issues if i.dimension == 'quality'][0]
        self.assertTrue(quality_issue.auto_fixable)

    def test_suggested_fix(self):
        issues = extract_issues(self.audit_failed)
        spec_issue = [i for i in issues if i.dimension == 'spec' and i.suggested_fix][0]
        self.assertEqual(spec_issue.suggested_fix, '添加 rate limiter')

    def test_format_issues_for_worker_non_empty(self):
        issues = extract_issues(self.audit_failed)
        formatted = format_issues_for_worker(issues)
        self.assertIn('退回修复清单', formatted)
        self.assertIn('[CRITICAL]', formatted)
        self.assertIn('缺少错误处理', formatted)
        self.assertIn('添加 rate limiter', formatted)
        self.assertIn('可自动修复', formatted)
        self.assertIn('[IMPORTANT]', formatted)
        self.assertIn('dev.py:42', formatted)

    def test_format_issues_empty(self):
        formatted = format_issues_for_worker([])
        self.assertIn('无具体问题', formatted)

    def test_save_structured_issues_creates_file(self):
        issues = extract_issues(self.audit_failed)
        path = save_structured_issues(issues, 'test_task_001')
        self.assertTrue(Path(path).exists())
        data = json.loads(Path(path).read_text())
        self.assertEqual(len(data), 5)
        self.assertEqual(data[0]['dimension'], 'spec')
        Path(path).unlink(missing_ok=True)


if __name__ == '__main__':
    unittest.main()
