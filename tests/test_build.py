"""端到端构建：固定构建信息、输出编码、计数与失败中止。"""

from __future__ import annotations

import unittest
from pathlib import Path

from achi.build.builder import BuildFailed, build
from achi.build.registry import seed_from_uninstall
from achi.checks import CheckOptions
from tests.support import (
    FIXED_BUILD_INFO,
    copy_framework_sources,
    workspace_tempdir,
)

NO_LANGUAGE_CHECKS = CheckOptions(syntax=False, api=False, types=False)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = workspace_tempdir()
        self.addCleanup(self.temp.cleanup)
        self.destination = Path(self.temp.name)
        self.project = copy_framework_sources(self.destination)

    def test_install_file_has_bom(self):
        result = build(
            self.project, info=FIXED_BUILD_INFO, options=NO_LANGUAGE_CHECKS)
        raw = self.project.install_path.read_bytes()
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))
        decoded = raw.decode('utf-8-sig')
        self.assertEqual(decoded.splitlines(), result.install.splitlines())

    def test_uninstall_uses_lf(self):
        build(self.project, info=FIXED_BUILD_INFO, options=NO_LANGUAGE_CHECKS)
        raw = self.project.uninstall_path.read_bytes()
        self.assertNotIn(b'\r\n', raw)
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))

    def test_build_count_increments(self):
        build(self.project, options=NO_LANGUAGE_CHECKS)
        self.assertEqual(self.project.counter_path.read_text().strip(), '1')
        build(self.project, options=NO_LANGUAGE_CHECKS)
        self.assertEqual(self.project.counter_path.read_text().strip(), '2')

    def test_explicit_info_does_not_touch_counter(self):
        build(self.project, info=FIXED_BUILD_INFO, options=NO_LANGUAGE_CHECKS)
        self.assertFalse(self.project.counter_path.exists())

    def test_function_multiline_literal_is_escaped(self):
        path = self.destination / '03_functions' / 'multiline.hpl'
        path.write_text(
            '/*\n用途说明。\n*/\n'
            "msg = '第一行\n    第二行'\n"
            'return msg\n',
            encoding='utf-8',
        )
        result = build(
            self.project, info=FIXED_BUILD_INFO, options=NO_LANGUAGE_CHECKS)
        self.assertIn(
            'customfunction add "multiline" '
            '"msg = \'第一行\\\\n    第二行\' | return msg"',
            result.install,
        )

    def test_event_listener_string_arguments_are_quoted(self):
        event = self.destination / '02_events' / 'quoted_listener.hpl'
        event.write_text(
            '/*\nEvent:\n  AddEntityServerEvent\n\nName:\n  demo/quoted_listener\n\n测试。\n*/\n'
            'return True\n',
            encoding='utf-8',
        )
        result = build(
            self.project, info=FIXED_BUILD_INFO, options=NO_LANGUAGE_CHECKS)
        self.assertIn('systemevent destroy "demo/quoted_listener"', result.install)
        self.assertIn(
            'systemevent listen "AddEntityServerEvent" "demo/quoted_listener"',
            result.install,
        )
        self.assertIn(
            'systemevent destroy "scheduler/tick"',
            result.uninstall,
        )

    def test_uninstall_seed_accepts_quoted_event_names(self):
        uninstall = self.destination / 'seed-destroy.mcfunction'
        uninstall.write_text(
            'systemevent destroy "demo/quoted_listener"\n'
            'customfunction remove "demo/func"\n',
            encoding='utf-8',
        )
        registry = seed_from_uninstall(uninstall)
        self.assertEqual(registry.events, ['demo/quoted_listener'])
        self.assertEqual(registry.functions, ['demo/func'])

    def test_failed_checks_stop_before_install(self):
        bad = self.destination / '03_functions' / 'bad.hpl'
        bad.write_text(
            '/*\n用途说明。\n*/\nx = 1 + \'a\'\nreturn True\n',
            encoding='utf-8')
        with self.assertRaises(BuildFailed) as caught:
            build(
                self.project,
                info=FIXED_BUILD_INFO,
                options=CheckOptions(
                    func_refs=False, syntax=False, api=False, types=True),
            )
        self.assertTrue(any('两侧必须同为 Str' in str(d)
                            for d in caught.exception.diagnostics))
        self.assertTrue(self.project.uninstall_path.exists())
        self.assertFalse(self.project.install_path.exists())


if __name__ == '__main__':
    unittest.main()
