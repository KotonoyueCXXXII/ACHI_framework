"""端到端构建：与重构前的黄金产物逐字对比。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from achi.build.builder import BuildFailed, build
from achi.checks import CheckOptions
from tests.support import (
    copy_framework_sources,
    golden_build_info,
    read_golden,
    workspace_tempdir,
)

NO_LANGUAGE_CHECKS = CheckOptions(syntax=False, api=False, types=False)


class GoldenBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = workspace_tempdir()
        self.addCleanup(self.temp.cleanup)
        self.destination = Path(self.temp.name)
        self.project = copy_framework_sources(self.destination)

    def test_install_and_uninstall_match_baseline(self):
        info = golden_build_info()
        result = build(self.project, info=info, options=NO_LANGUAGE_CHECKS)
        self.assertEqual(result.install, read_golden('install.mcfunction.txt'))
        self.assertEqual(result.uninstall, read_golden('uninstall.mcfunction.txt'))

    def test_registry_matches_baseline(self):
        build(self.project, info=golden_build_info(), options=NO_LANGUAGE_CHECKS)
        self.assertEqual(
            json.loads(self.project.registry_path.read_text(encoding='utf-8')),
            json.loads(read_golden('registry.json')),
        )

    def test_install_file_has_bom(self):
        result = build(
            self.project, info=golden_build_info(), options=NO_LANGUAGE_CHECKS)
        raw = self.project.install_path.read_bytes()
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))
        decoded = raw.decode('utf-8-sig')
        self.assertEqual(decoded.splitlines(), result.install.splitlines())

    def test_uninstall_uses_lf(self):
        build(self.project, info=golden_build_info(), options=NO_LANGUAGE_CHECKS)
        raw = self.project.uninstall_path.read_bytes()
        self.assertNotIn(b'\r\n', raw)
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))

    def test_build_count_increments(self):
        build(self.project, options=NO_LANGUAGE_CHECKS)
        self.assertEqual(self.project.counter_path.read_text().strip(), '1')
        build(self.project, options=NO_LANGUAGE_CHECKS)
        self.assertEqual(self.project.counter_path.read_text().strip(), '2')

    def test_explicit_info_does_not_touch_counter(self):
        build(self.project, info=golden_build_info(), options=NO_LANGUAGE_CHECKS)
        self.assertFalse(self.project.counter_path.exists())

    def test_failed_checks_stop_before_install(self):
        bad = self.destination / '03_functions' / 'bad.hpl'
        bad.write_text(
            '/*\nArgs:\n  无。\n*/\nx = 1 + \'a\'\nreturn True\n',
            encoding='utf-8')
        with self.assertRaises(BuildFailed) as caught:
            build(
                self.project,
                info=golden_build_info(),
                options=CheckOptions(
                    func_refs=False, form_refs=False, syntax=False,
                    api=False, types=True),
            )
        self.assertTrue(any('两侧必须同为 Str' in str(d)
                            for d in caught.exception.diagnostics))
        self.assertTrue(self.project.uninstall_path.exists())
        self.assertFalse(self.project.install_path.exists())


if __name__ == '__main__':
    unittest.main()
