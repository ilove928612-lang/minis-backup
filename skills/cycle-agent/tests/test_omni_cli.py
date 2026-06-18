import importlib.util
import tempfile
import unittest
from pathlib import Path

OMNI_PATH = Path('/var/minis/skills/cycle-agent/omni.py')
spec = importlib.util.spec_from_file_location('omni', OMNI_PATH)
omni = importlib.util.module_from_spec(spec)
spec.loader.exec_module(omni)


class OmniCliTests(unittest.TestCase):
    def test_detect_phase_design(self):
        self.assertEqual(omni.detect_phase('推进 omni agent 项目'), 2)
        self.assertEqual(omni.detect_phase('设计一个项目架构'), 2)

    def test_detect_phase_review(self):
        self.assertEqual(omni.detect_phase('review code 安全审查'), 4)

    def test_detect_phase_debug(self):
        self.assertEqual(omni.detect_phase('这个 bug 需要调试修复'), 6)

    def test_assets_for_phase(self):
        assets = omni.assets_for_phase(4, 3)
        self.assertTrue(assets)
        self.assertTrue(any('review' in a['file'].lower() or 'security' in a['file'].lower() for a in assets))

    def test_domain_detection(self):
        d = omni.detect_domain('帮我分析 CSV 数据并画图')
        self.assertIsNotNone(d)
        self.assertEqual(d['id'], 'data')
        self.assertEqual(omni.detect_phase('帮我分析 CSV 数据并画图'), 3)
        self.assertEqual(omni.detect_domain('写一个30秒短视频分镜')['id'], 'film')
        self.assertEqual(omni.detect_domain('调研几个框架怎么选型')['id'], 'research')
        self.assertEqual(omni.detect_domain('帮我写 README 文档')['id'], 'documentation')

    def test_phase3_asset_priority(self):
        assets = omni.assets_for_phase(3, 2)
        self.assertEqual(assets[0]['file'], 'lattice-code-forge.md')

    def test_domain_specific_run_plan(self):
        plan = omni.make_run_plan('帮我分析 CSV 数据并画图')
        self.assertIn('能力域: 数据分析', plan)
        self.assertIn('读取数据文件并识别编码/分隔符', plan)
        self.assertIn('图表 PNG', plan)
        self.assertIn('/var/minis/attachments/', plan)

    def test_scaffold_files_data(self):
        files = omni.scaffold_files('data', '销售数据分析')
        self.assertIn('analyze.py', files)
        self.assertIn('report.md', files)
        self.assertIn('data/.gitkeep', files)
        self.assertIn('matplotlib.use', files['analyze.py'])
        self.assertIn('summary.json', files['analyze.py'])
        self.assertIn('/var/minis/attachments', files['analyze.py'])

    def test_scaffold_files_film(self):
        files = omni.scaffold_files('film', '短视频分镜')
        self.assertIn('storyboard.md', files)
        self.assertIn('prompts.md', files)

    def test_detect_scaffold_domain(self):
        with tempfile.TemporaryDirectory(dir='/var/minis/workspace') as d:
            root = Path(d)
            (root / 'plan.md').write_text('能力域: 数据分析', encoding='utf-8')
            (root / 'data').mkdir()
            (root / 'analyze.py').write_text('print("ok")', encoding='utf-8')
            self.assertEqual(omni.detect_scaffold_domain(root), 'data')

    def test_project_status_data(self):
        with tempfile.TemporaryDirectory(dir='/var/minis/workspace') as d:
            root = Path(d)
            (root / 'plan.md').write_text('能力域: 数据分析', encoding='utf-8')
            (root / 'data').mkdir()
            (root / 'data' / 'x.csv').write_text('a,b\n1,2\n', encoding='utf-8')
            (root / 'analyze.py').write_text('print("ok")', encoding='utf-8')
            st = omni.project_status(root)
            self.assertEqual(st['domain_id'], 'data')
            self.assertEqual(st['data_files'], 1)

    def test_project_status_creative_and_research_outputs(self):
        with tempfile.TemporaryDirectory(dir='/var/minis/workspace') as d:
            root = Path(d)
            (root / 'plan.md').write_text('能力域: 创意设计', encoding='utf-8')
            (root / 'brief.md').write_text('用途: 海报', encoding='utf-8')
            (root / 'prompts.md').write_text('prompt', encoding='utf-8')
            (root / 'outputs').mkdir()
            (root / 'outputs' / 'creative-summary.json').write_text('{}', encoding='utf-8')
            st = omni.project_status(root)
            self.assertTrue(st['has_report'])
        with tempfile.TemporaryDirectory(dir='/var/minis/workspace') as d:
            root = Path(d)
            (root / 'plan.md').write_text('能力域: 研究调研', encoding='utf-8')
            (root / 'sources.md').write_text('| A | 一手 | 2026 | 结论 | 高 | |\n', encoding='utf-8')
            (root / 'matrix.md').write_text('matrix', encoding='utf-8')
            (root / 'report.md').write_text('report', encoding='utf-8')
            (root / 'outputs').mkdir()
            st = omni.project_status(root)
            self.assertFalse(st['has_report'])
            (root / 'outputs' / 'research-summary.json').write_text('{}', encoding='utf-8')
            st = omni.project_status(root)
            self.assertTrue(st['has_report'])

    def test_security_pattern_definition_filter(self):
        text = "SECURITY_PATTERNS = [\n    ('P1', 'TLS 校验关闭 verify=False', r'verify\\s*=\\s*False'),\n]\n"
        pos = text.find('verify\\s*=')
        self.assertGreaterEqual(pos, 0)
        self.assertTrue(omni.is_security_pattern_definition(text, pos))

    def test_parse_documentation_target_requires_explicit_key(self):
        with tempfile.TemporaryDirectory(dir='/var/minis/workspace') as d:
            root = Path(d)
            (root / 'README.md').write_text('/var/minis/attachments should not count', encoding='utf-8')
            (root / 'checklist.md').write_text('- 文档对象: /var/minis/skills/cycle-agent\n', encoding='utf-8')
            self.assertEqual(omni.parse_documentation_target(root), '/var/minis/skills/cycle-agent')

    def test_parse_film_brief(self):
        with tempfile.TemporaryDirectory(dir='/var/minis/workspace') as d:
            root = Path(d)
            (root / 'brief.md').write_text(
                '- 平台/时长: 抖音/30s\n- 受众: 18-35岁\n- 情绪: 燃\n- 核心一句话: AI 改变创作\n', encoding='utf-8'
            )
            b = omni.parse_film_brief(root)
            self.assertEqual(b['platform'], '抖音')
            self.assertEqual(b['duration'], '30s')
            self.assertEqual(b['audience'], '18-35岁')
            self.assertEqual(b['mood'], '燃')
            self.assertEqual(b['core'], 'AI 改变创作')

    def test_parse_creative_brief(self):
        with tempfile.TemporaryDirectory(dir='/var/minis/workspace') as d:
            root = Path(d)
            (root / 'brief.md').write_text(
                '- 用途: 海报\n- 受众: 18-35岁\n- 尺寸: 16:9\n- 风格: 极简\n- 文案: AI 改变创作\n- 禁忌: 复杂背景\n',
                encoding='utf-8',
            )
            b = omni.parse_creative_brief(root)
            self.assertEqual(b['usage'], '海报')
            self.assertEqual(b['audience'], '18-35岁')
            self.assertEqual(b['size'], '16:9')
            self.assertEqual(b['style'], '极简')
            self.assertEqual(b['copy'], 'AI 改变创作')
            self.assertEqual(b['avoid'], '复杂背景')

    def test_inspect_small_python_project(self):
        with tempfile.TemporaryDirectory(dir='/var/minis/workspace') as d:
            root = Path(d)
            (root / 'README.md').write_text('# Demo\n', encoding='utf-8')
            (root / 'app.py').write_text(
                'import json\n\ndef main():\n    return json.dumps({"ok": True})\n\nif __name__ == "__main__":\n    print(main())\n',
                encoding='utf-8',
            )
            (root / 'tests').mkdir()
            (root / 'tests' / 'test_app.py').write_text('def test_placeholder():\n    assert True\n', encoding='utf-8')
            report = omni.inspect_project(root)
            self.assertIn('Omni Inspect Report', report)
            self.assertIn('类型: `python`', report)
            self.assertNotIn('缺 README.md', report)
            self.assertNotIn('未发现测试目录/测试文件', report)


if __name__ == '__main__':
    unittest.main()
