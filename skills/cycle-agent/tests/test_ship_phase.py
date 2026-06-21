import tempfile
import unittest
from pathlib import Path
from dataclasses import dataclass, asdict

from team_engine import (
    Task,
    generate_ship_report,
    append_to_changelog,
    CHANGELOG_PATH,
    REPORTS_DIR,
)


class ShipPhaseTests(unittest.TestCase):
    def setUp(self):
        self.task = Task(
            id='task_ship_test',
            title='添加用户登录功能',
            description='实现基本的用户登录',
            status='completed',
            role='coder',
            task_type='code',
            result_summary='实现了 login() 函数，添加了密码校验和 token 生成。\n测试全部通过。',
            spec_score=90,
            quality_score=85,
            security_score=80,
            technical_score=88,
        )
        self.audit_result = {
            'total_score': 86,
            'spec': {'score': 90, 'issues': []},
            'quality': {'score': 85, 'issues': []},
            'security': {'score': 80, 'issues': []},
            'technical': {'score': 88, 'issues': []},
            'architecture': {'score': 85, 'issues': []},
        }

    def test_generate_ship_report_returns_path(self):
        path = generate_ship_report(self.task, self.audit_result)
        self.assertTrue(path.startswith(str(REPORTS_DIR)))
        self.assertIn('ship_', path)
        self.assertIn('task_ship_test', path)

    def test_ship_report_contains_key_info(self):
        path = generate_ship_report(self.task, self.audit_result)
        content = Path(path).read_text()
        self.assertIn('Ship 报告', content)
        self.assertIn('用户登录', content)
        self.assertIn('86/100', content)
        self.assertIn('Spec', content)
        Path(path).unlink(missing_ok=True)

    def test_ship_report_includes_scores(self):
        path = generate_ship_report(self.task, self.audit_result)
        content = Path(path).read_text()
        self.assertIn('90/100', content)   # spec
        self.assertIn('85/100', content)   # quality
        self.assertIn('80/100', content)   # security
        self.assertIn('88/100', content)   # technical
        Path(path).unlink(missing_ok=True)

    def test_append_to_changelog_creates_file(self):
        # 备份原文件
        original = None
        if CHANGELOG_PATH.exists():
            original = CHANGELOG_PATH.read_text()
        
        self.task.result_summary = '添加用户登录功能'
        append_to_changelog(self.task, self.audit_result)
        
        self.assertTrue(CHANGELOG_PATH.exists())
        content = CHANGELOG_PATH.read_text()
        self.assertIn('用户登录功能', content)
        self.assertIn('[CODE]', content)
        self.assertIn(self.task.id, content)
        
        if original is not None:
            CHANGELOG_PATH.write_text(original)
        else:
            CHANGELOG_PATH.unlink(missing_ok=True)

    def test_append_to_changelog_appends(self):
        # 写一个初始内容
        CHANGELOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CHANGELOG_PATH.write_text('# Changelog\n\n## v1.0\n\nInitial release\n\n')
        
        self.task.result_summary = '第二次提交'
        append_to_changelog(self.task, self.audit_result)
        
        content = CHANGELOG_PATH.read_text()
        self.assertIn('# Changelog', content)
        self.assertIn('## v1.0', content)
        self.assertIn('第二次提交', content)
        self.assertIn('[CODE]', content)
        
        CHANGELOG_PATH.write_text('# Changelog\n\n')  # 清理

    def test_changelog_entry_format(self):
        self.task.result_summary = '修复 XX 问题'
        append_to_changelog(self.task, self.audit_result)
        content = CHANGELOG_PATH.read_text()
        # 验证格式: ### [CODE] 标题 (日期)
        import re
        self.assertIsNotNone(re.search(r'### \[CODE\]', content))
        CHANGELOG_PATH.unlink(missing_ok=True)


if __name__ == '__main__':
    unittest.main()
