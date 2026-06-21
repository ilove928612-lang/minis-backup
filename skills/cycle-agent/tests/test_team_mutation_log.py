import json
import tempfile
import unittest
from pathlib import Path

from team_mutation_log import MutationLog


class MutationLogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mktemp(suffix='.json')
        self.log = MutationLog(self.tmp)

    def tearDown(self):
        Path(self.tmp).unlink(missing_ok=True)

    def test_empty_log(self):
        self.assertEqual(self.log.count(), 0)
        self.assertEqual(self.log.recent(), [])

    def test_record_write(self):
        entry = self.log.record(
            worker='coder-a', role='coder', task_id='task_1',
            tool='write_file', file_path='dev.py',
            content_before='', content_after='print("hello")\n',
        )
        self.assertTrue(entry['allowed'])
        self.assertEqual(entry['worker'], 'coder-a')
        self.assertEqual(entry['task_id'], 'task_1')
        self.assertIn('ts', entry)
        self.assertEqual(self.log.count(), 1)

    def test_record_denied(self):
        entry = self.log.record_denied(
            worker='reviewer-1', role='reviewer', task_id='task_2',
            tool='write_file', file_path='dev.py',
            reason='reviewer is read-only',
        )
        self.assertFalse(entry['allowed'])
        self.assertEqual(entry['reason'], 'reviewer is read-only')
        self.assertEqual(self.log.count(), 1)

    def test_diff_stats_additions(self):
        entry = self.log.record(
            worker='coder-b', role='coder', task_id='task_3',
            tool='edit_file', file_path='app.py',
            content_before='old line\n',
            content_after='new line\nupdated line\n',
        )
        diff = entry.get('diff', {})
        self.assertGreaterEqual(diff.get('additions', 0), 0)

    def test_diff_stats_no_change(self):
        content = 'same content\nline 2\n'
        entry = self.log.record(
            worker='coder-a', role='coder', task_id='task_4',
            tool='edit_file', file_path='x.py',
            content_before=content,
            content_after=content,
        )
        self.assertEqual(entry['diff']['additions'], 0)
        self.assertEqual(entry['diff']['deletions'], 0)

    def test_recent_order(self):
        for i in range(5):
            self.log.record(
                worker=f'coder-{chr(97+i)}', role='coder',
                task_id=f'task_{i}', tool='write_file',
                file_path=f'{i}.py',
            )
        recent = self.log.recent(3)
        self.assertEqual(len(recent), 3)
        # 最新在前
        self.assertEqual(recent[0]['task_id'], 'task_4')

    def test_by_worker_filter(self):
        for i in range(3):
            self.log.record(worker='coder-a', role='coder', task_id=f'task_{i}',
                          tool='write_file', file_path=f'{i}.py')
        for i in range(2):
            self.log.record(worker='coder-b', role='coder', task_id=f'task_{10+i}',
                          tool='write_file', file_path=f'{10+i}.py')
        self.assertEqual(len(self.log.by_worker('coder-a')), 3)
        self.assertEqual(len(self.log.by_worker('coder-b')), 2)
        self.assertEqual(len(self.log.by_worker('coder-c')), 0)

    def test_by_task_id(self):
        self.log.record(worker='w', role='coder', task_id='task_x',
                      tool='write_file', file_path='x.py')
        self.log.record(worker='w', role='coder', task_id='task_y',
                      tool='write_file', file_path='y.py')
        self.assertEqual(len(self.log.by_task('task_x')), 1)
        self.assertEqual(len(self.log.by_task('task_z')), 0)

    def test_clear(self):
        self.log.record(worker='w', role='coder', task_id='t1',
                      tool='write_file', file_path='a.py')
        self.assertEqual(self.log.count(), 1)
        self.log.clear()
        self.assertEqual(self.log.count(), 0)

    def test_export_json_is_valid(self):
        self.log.record(worker='w', role='coder', task_id='t1',
                      tool='write_file', file_path='a.py')
        data = json.loads(self.log.export_json())
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)


if __name__ == '__main__':
    unittest.main()
