import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import team_engine


class TeamEngineCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="team_engine_test_"))
        self.old_team = team_engine.TEAM_DIR
        self.old_tasks = team_engine.TASKS_DIR
        self.old_mail = team_engine.MAILBOX_DIR
        self.old_reports = team_engine.REPORTS_DIR
        self.old_audits = team_engine.AUDIT_DIR
        team_engine.TEAM_DIR = self.tmp
        team_engine.TASKS_DIR = self.tmp / "tasks"
        team_engine.MAILBOX_DIR = self.tmp / "mailboxes"
        team_engine.REPORTS_DIR = self.tmp / "reports"
        team_engine.AUDIT_DIR = self.tmp / "audits"
        for d in [team_engine.TASKS_DIR, team_engine.MAILBOX_DIR, team_engine.REPORTS_DIR, team_engine.AUDIT_DIR]:
            d.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        team_engine.TEAM_DIR = self.old_team
        team_engine.TASKS_DIR = self.old_tasks
        team_engine.MAILBOX_DIR = self.old_mail
        team_engine.REPORTS_DIR = self.old_reports
        team_engine.AUDIT_DIR = self.old_audits
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_message_bus_send_and_consume(self):
        bus = team_engine.MessageBus()
        bus.send("security", "coder-a", "check auth.py", "worker_message", "task1")
        msgs = bus.read_inbox("coder-a")
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]["from_agent"], "security")
        self.assertEqual(msgs[0]["msg_type"], "worker_message")
        self.assertEqual(bus.read_inbox("coder-a"), [])

    def test_task_persistence_with_role_skill_and_type(self):
        task = team_engine.create_task(
            "写测试", "补测试", role="tester", skill_name="test-driven-development", task_type="test"
        )
        loaded = team_engine.load_task(task.id)
        self.assertEqual(loaded.role, "tester")
        self.assertEqual(loaded.skill_name, "test-driven-development")
        self.assertEqual(loaded.task_type, "test")
        self.assertEqual(loaded.status, "pending")

    def test_worker_tools_read_only_have_no_write_or_edit(self):
        tools = team_engine.get_worker_tools("read_only")
        names = {t["function"]["name"] for t in tools}
        self.assertIn("bash", names)
        self.assertIn("read_file", names)
        self.assertIn("glob", names)
        self.assertIn("send_message", names)
        self.assertNotIn("write_file", names)
        self.assertNotIn("edit_file", names)

    def test_worker_tools_full_include_write_and_edit(self):
        tools = team_engine.get_worker_tools("full")
        names = {t["function"]["name"] for t in tools}
        self.assertIn("write_file", names)
        self.assertIn("edit_file", names)
        self.assertIn("send_message", names)

    def test_recommend_skills_has_results_for_debugging(self):
        recs = team_engine.recommend_skills(team_engine.SKILL_REGISTRY, "修复测试失败", "debug failing tests")
        self.assertTrue(recs)
        names = [s["name"] for s, _ in recs]
        self.assertTrue(any(n in names for n in ["systematic-debugging", "test-driven-development", "verification-before-completion"]))

    def test_architecture_audit_no_diff_is_clean(self):
        with patch.object(team_engine, "_run_cmd", return_value=(0, "", "")):
            result = team_engine.audit_architecture("无改动任务", "没有代码改动")
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["issues"], [])

    def test_info_task_full_audit_does_not_require_diff(self):
        task = team_engine.create_task("统计行数", "统计 dev.py 行数", role="coder", task_type="info")
        task.result_summary = "dev.py 总行数为 1200。证据: wc -l dev.py -> 1200 dev.py"
        with patch.object(team_engine, "audit_technical", return_value={"score": 100, "issues": [], "tests": "Ran 1 test"}), \
             patch.object(team_engine, "llm", return_value='{"score": 95, "issues": [], "summary": "已完成"}'):
            result = team_engine.run_full_audit(task)
        self.assertTrue(result["passed"])
        self.assertGreaterEqual(result["total_score"], 90)

    def test_worker_execute_tool_bash(self):
        result = team_engine._worker_execute_tool("bash", {"command": "echo team_engine_test"})
        self.assertIn("team_engine_test", result)

    def test_worker_execute_tool_cmd_alias(self):
        # _worker_execute_tool itself expects normalized command; alias normalization is in worker_agent_turn.
        result = team_engine._worker_execute_tool("bash", {"command": "printf ok"})
        self.assertEqual(result, "ok")

    def test_quick_execute_info_count_task(self):
        task = team_engine.create_task("统计 dev.py 行数", "统计 dev.py 文件行数", role="coder", task_type="info")
        result = team_engine.quick_execute_task(task, "coder")
        self.assertIn("完成", result)
        self.assertIn("Python校验", result)

    def test_quick_execute_unmatched_returns_empty(self):
        task = team_engine.create_task("实现复杂新功能", "需要修改多个模块", role="coder", task_type="code")
        result = team_engine.quick_execute_task(task, "coder")
        self.assertEqual(result, "")


if __name__ == "__main__":
    unittest.main()
