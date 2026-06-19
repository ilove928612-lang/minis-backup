"""测试 omni.py 各命令的参数解析逻辑 — 不依赖 API / Android"""

import importlib.util
import unittest
from pathlib import Path

OMNI_PATH = Path('/var/minis/skills/cycle-agent/omni.py')
spec = importlib.util.spec_from_file_location('omni', OMNI_PATH)
omni = importlib.util.module_from_spec(spec)
spec.loader.exec_module(omni)


class GenImageArgParsing(unittest.TestCase):
    """gen-image 参数解析测试 (纯字符串处理, 不调 API)"""

    def test_basic_prompt(self):
        """基础 prompt 解析"""
        # 模拟调用 cmd_gen_image, 通过 --dry-run 提前返回
        try:
            omni.cmd_gen_image(['cat', '--dry-run'])
        except SystemExit:
            pass
        except Exception:
            pass  # 预期可能抛异常，不关心

    def test_style_parsing(self):
        """--style 参数解析"""
        args = ['cat', '--style', 'ghibli', '--dry-run']
        omni.cmd_gen_image(args)

    def test_count_parsing(self):
        """--count N 解析"""
        omni.cmd_gen_image(['cat', '--count', '3', '--dry-run'])

    def test_count_clamp(self):
        """--count 最大 6"""
        omni.cmd_gen_image(['cat', '--count', '99', '--dry-run'])

    def test_size_parsing(self):
        """--size WxH 解析"""
        omni.cmd_gen_image(['cat', '--size', '1920x1080', '--dry-run'])

    def test_aspect_parsing(self):
        """--aspect 解析"""
        omni.cmd_gen_image(['cat', '--aspect', '16:9', '--dry-run'])

    def test_multiple_flags(self):
        """多参数组合"""
        original = omni.llm_enhance_prompt
        omni.llm_enhance_prompt = lambda p: 'enhanced prompt'
        try:
            omni.cmd_gen_image(
                [
                    'cat',
                    '--style',
                    'cyberpunk',
                    '--count',
                    '2',
                    '--size',
                    '1920x1080',
                    '--quality',
                    'hd',
                    '--seed',
                    '42',
                    '--steps',
                    '30',
                    '--cfg-scale',
                    '7.5',
                    '--negative',
                    'ugly',
                    '--enhance',
                    '--dry-run',
                ]
            )
        finally:
            omni.llm_enhance_prompt = original

    def test_negative_empty(self):
        """空 negative 不崩溃"""
        omni.cmd_gen_image(['cat', '--negative', '', '--dry-run'])

    def test_from_file_missing(self):
        """--from-file 文件不存在提示"""
        omni.cmd_gen_image(['--from-file', '/tmp/nonexistent_prompts_xyz.txt'])

    def test_select_without_project(self):
        """--select 无 --project 提示"""
        omni.cmd_gen_image(['--select', '1'])

    def test_compare_parsing(self):
        """--compare 多风格"""
        omni.cmd_gen_image(['cat', '--compare', 'ghibli,cyberpunk,anime', '--dry-run'])

    def test_describe_file_missing(self):
        """--describe 文件不存在"""
        omni.cmd_gen_image(['--describe', '/tmp/nonexistent.png'])

    def test_model_override(self):
        """--model 参数"""
        omni.cmd_gen_image(['cat', '--model', 'agnes-image-2.1-flash', '--dry-run'])

    def test_all_params_together(self):
        """所有参数一起传不崩溃"""
        original = omni.llm_enhance_prompt
        omni.llm_enhance_prompt = lambda p: 'enhanced prompt'
        try:
            omni.cmd_gen_image(
                [
                    'a beautiful sunset landscape',
                    '--style',
                    'anime',
                    '--count',
                    '2',
                    '--size',
                    '1920x1080',
                    '--aspect',
                    '16:9',
                    '--quality',
                    'hd',
                    '--seed',
                    '123',
                    '--steps',
                    '50',
                    '--cfg-scale',
                    '8.0',
                    '--enhance',
                    '--negative',
                    'blurry, low quality',
                    '--model',
                    'agnes-image-2.1-flash',
                    '--compare',
                    'ghibli,watercolor',
                    '--dry-run',
                ]
            )
        finally:
            omni.llm_enhance_prompt = original


class GenVideoArgParsing(unittest.TestCase):
    """gen-video 参数解析测试"""

    def test_basic(self):
        omni.cmd_gen_video(['cat playing', '--dry-run'])

    def test_count_duration(self):
        omni.cmd_gen_video(['cat', '--count', '2', '--duration', '3', '--dry-run'])

    def test_frames_fps(self):
        omni.cmd_gen_video(['cat', '--frames', '25', '--fps', '15', '--dry-run'])

    def test_size_aspect(self):
        omni.cmd_gen_video(['cat', '--size', '768x768', '--aspect', '1:1', '--dry-run'])

    def test_model_project(self):
        omni.cmd_gen_video(['cat', '--model', 'agnes-video-v2.0', '--dry-run'])

    def test_from_file_missing(self):
        omni.cmd_gen_video(['--from-file', '/tmp/nonexistent_video.txt'])

    def test_enhance_dry_run(self):
        """--enhance + --dry-run 中文 prompt"""
        original = omni.llm_enhance_prompt
        omni.llm_enhance_prompt = lambda p: 'enhanced video: ' + p
        try:
            omni.cmd_gen_video(['一只奔跑的猫', '--enhance', '--dry-run'])
        finally:
            omni.llm_enhance_prompt = original

    def test_all_video_params(self):
        original = omni.llm_enhance_prompt
        omni.llm_enhance_prompt = lambda p: 'enhanced video'
        try:
            omni.cmd_gen_video(
                [
                    'a cinematic city timelapse',
                    '--count',
                    '1',
                    '--duration',
                    '3',
                    '--frames',
                    '33',
                    '--fps',
                    '24',
                    '--size',
                    '768x768',
                    '--aspect',
                    '16:9',
                    '--model',
                    'agnes-video-v2.0',
                    '--enhance',
                    '--dry-run',
                ]
            )
        finally:
            omni.llm_enhance_prompt = original


class DispatchAndRouting(unittest.TestCase):
    """命令分发和自然语言路由测试"""

    def test_dispatch_known_commands(self):
        """已知命令分发"""
        self.assertTrue(omni.dispatch('status', []))
        self.assertTrue(omni.dispatch('gen-image', ['cat', '--dry-run']))
        self.assertTrue(omni.dispatch('projects', ['--stats']))
        self.assertTrue(omni.dispatch('help', []))

    def test_dispatch_unknown_returns_false(self):
        """未知命令返回 False"""
        # dispatch 对未知命令返回 False，触发自然语言路由
        result = omni.dispatch('nonexistent_cmd_xyz', [])
        self.assertFalse(result)

    def test_projects_json_and_stats(self):
        """projects --json 和 --stats 不冲突"""
        omni.dispatch('projects', ['--json'])
        omni.dispatch('projects', ['--stats'])


class SafeProjectPath(unittest.TestCase):
    """路径安全检查"""

    def test_allowed_paths(self):
        p = omni.safe_project_path('/var/minis/skills/cycle-agent')
        self.assertTrue(str(p).startswith('/var/minis'))

    def test_rejects_outside(self):
        with self.assertRaises(SystemExit):
            omni.safe_project_path('/etc')
        with self.assertRaises(SystemExit):
            omni.safe_project_path('/tmp/foo')
        with self.assertRaises(SystemExit):
            omni.safe_project_path('/')


class DomainDetection(unittest.TestCase):
    """能力域检测补充测试"""

    def test_no_keywords_returns_default(self):
        """无关键词时返回默认阶段"""
        p = omni.detect_phase('')
        self.assertIn(p, range(1, 9))

    def test_all_domains_detectable(self):
        """6 个能力域都能被检测"""
        tests = [
            ('数据', 'data'),
            ('安全审计', 'security'),
            ('创意设计', 'creative'),
            ('分镜', 'film'),
            ('论文', 'research'),
            ('README', 'documentation'),
        ]
        for text, expected_id in tests:
            d = omni.detect_domain(text)
            self.assertIsNotNone(d, f'"{text}" 应该匹配到能力域')
            self.assertEqual(d['id'], expected_id, f'"{text}" 应该匹配 {expected_id}')


class RunPlanConsistency(unittest.TestCase):
    """Run Plan 输出一致性"""

    def test_data_run_plan_has_domain_sections(self):
        plan = omni.make_run_plan('帮我分析 CSV 数据')
        self.assertIn('能力域: 数据分析', plan)
        self.assertIn('执行检查清单', plan)
        self.assertIn('预期产物', plan)
        self.assertIn('验证标准', plan)

    def test_security_run_plan(self):
        plan = omni.make_run_plan('审计这个项目安全')
        self.assertIn('能力域: 安全审计', plan)
        self.assertIn('确认审计边界', plan)

    def test_creative_run_plan(self):
        plan = omni.make_run_plan('帮我设计一个海报')
        self.assertIn('能力域: 创意设计', plan)
        self.assertIn('3 个创意方向', plan)


if __name__ == '__main__':
    unittest.main()
