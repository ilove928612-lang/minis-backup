import json
import tempfile
import time
import unittest
from pathlib import Path

from team_stats import TeamStatsCollector, TeamStatsSnapshot


class TeamStatsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='stats_test_'))
        self.c = TeamStatsCollector(self.tmp)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_empty_collector(self):
        self.assertEqual(len(self.c.all_worker_summaries()), 0)

    def test_register_worker(self):
        self.c.register_worker('coder-a', 'coder', 'task_1')
        s = self.c.worker_summary('coder-a')
        self.assertEqual(s['worker'], 'coder-a')
        self.assertEqual(s['role'], 'coder')
        self.assertEqual(s['task'], 'task_1')
        self.assertEqual(s['llm_calls'], 0)

    def test_record_llm_call(self):
        self.c.register_worker('coder-a', 'coder')
        self.c.record_llm_call('coder-a', 500, 200, 1500)
        s = self.c.worker_summary('coder-a')
        self.assertEqual(s['llm_calls'], 1)
        self.assertEqual(s['token_input'], 500)
        self.assertEqual(s['token_output'], 200)
        self.assertGreaterEqual(s['elapsed_ms'], 0)

    def test_record_tool_call(self):
        self.c.register_worker('coder-a', 'coder')
        self.c.record_tool_call('coder-a')
        s = self.c.worker_summary('coder-a')
        self.assertEqual(s['tool_calls'], 1)

    def test_record_status(self):
        self.c.register_worker('coder-a', 'coder')
        self.c.record_status('coder-a', 'submitted')
        s = self.c.worker_summary('coder-a')
        self.assertEqual(s['status'], 'submitted')

    def test_record_rework(self):
        self.c.register_worker('coder-a', 'coder')
        self.c.record_rework('coder-a')
        self.c.record_rework('coder-a')
        s = self.c.worker_summary('coder-a')
        self.assertEqual(s['rework_count'], 2)

    def test_worker_not_found(self):
        s = self.c.worker_summary('nonexistent')
        self.assertIsNone(s)

    def test_snapshot_basic(self):
        self.c.register_worker('w1', 'coder', 't1')
        self.c.record_llm_call('w1', 1000, 500, 2000)
        self.c.record_tool_call('w1')
        self.c.record_status('w1', 'completed')
        snap = self.c.snapshot(round_num=2, goal='test goal')
        self.assertEqual(snap.round_num, 2)
        self.assertEqual(snap.goal, 'test goal')
        self.assertEqual(snap.total_llm_calls, 1)
        self.assertEqual(snap.total_tool_calls, 1)
        self.assertEqual(snap.total_token_input, 1000)
        self.assertEqual(snap.total_token_output, 500)
        self.assertEqual(snap.tasks_completed, 1)

    def test_snapshot_counts_completed_failed(self):
        self.c.register_worker('w1', 'coder', 't1')
        self.c.register_worker('w2', 'coder', 't2')
        self.c.record_status('w1', 'completed')
        self.c.record_status('w2', 'failed')
        snap = self.c.snapshot()
        self.assertEqual(snap.tasks_completed, 1)
        self.assertEqual(snap.tasks_failed, 1)

    def test_save_snapshot_creates_file(self):
        snap = self.c.snapshot()
        path = self.c.save_snapshot(snap)
        self.assertTrue(Path(path).exists())
        data = json.loads(Path(path).read_text())
        self.assertIn('total_llm_calls', data)

    def test_clear_resets_workers(self):
        self.c.register_worker('w1', 'coder')
        self.assertEqual(len(self.c.all_worker_summaries()), 1)
        self.c.clear()
        self.assertEqual(len(self.c.all_worker_summaries()), 0)

    def test_format_report_includes_info(self):
        self.c.register_worker('coder-a', 'coder', 't1')
        self.c.record_llm_call('coder-a', 100, 50, 800)
        self.c.record_tool_call('coder-a')
        self.c.record_status('coder-a', 'completed')
        snap = self.c.snapshot(round_num=1, goal='fix bugs')
        report = self.c.format_report(snap)
        self.assertIn('团队统计报告', report)
        self.assertIn('fix bugs', report)
        self.assertIn('coder-a', report)
        self.assertIn('LLM 调用', report)
        self.assertIn('工具调用', report)

    def test_persistence_across_reload(self):
        self.c.register_worker('w1', 'coder', 't1')
        self.c.record_llm_call('w1', 200, 100, 1000)
        self.c.record_tool_call('w1')

        c2 = TeamStatsCollector(self.tmp)
        s = c2.worker_summary('w1')
        self.assertEqual(s['llm_calls'], 1)
        self.assertEqual(s['tool_calls'], 1)
        self.assertEqual(s['token_input'], 200)


if __name__ == '__main__':
    unittest.main()
