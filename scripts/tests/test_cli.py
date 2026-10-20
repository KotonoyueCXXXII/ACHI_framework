"""命令行参数与入口行为。"""

from __future__ import annotations

import unittest

from cli.main import parse_args, split_command
from paths import Project


class ArgumentTests(unittest.TestCase):
    def test_all_checks_enabled_by_default(self):
        args = parse_args([])
        self.assertTrue(args.check_func_refs)
        self.assertTrue(args.check_form_refs)
        self.assertTrue(args.check_syntax)
        self.assertTrue(args.check_api)
        self.assertTrue(args.check_types)

    def test_each_check_can_be_disabled(self):
        args = parse_args([
            '--no-check-func-refs', '--no-check-form-refs',
            '--no-check-syntax', '--no-check-api', '--no-check-types',
        ])
        self.assertFalse(args.check_func_refs)
        self.assertFalse(args.check_form_refs)
        self.assertFalse(args.check_syntax)
        self.assertFalse(args.check_api)
        self.assertFalse(args.check_types)

    def test_subcommands_are_split_from_build_flags(self):
        self.assertEqual(split_command([]), ('build', []))
        self.assertEqual(split_command(['--no-check-types']),
                         ('build', ['--no-check-types']))
        self.assertEqual(split_command(['check']), ('check', []))
        self.assertEqual(split_command(['test']), ('test', []))
        self.assertEqual(split_command(['test', 'extra']),
                         ('test', ['extra']))


class ProjectTests(unittest.TestCase):
    def test_default_project_points_at_repository_root(self):
        project = Project.default()
        self.assertTrue((project.root / '01_init').is_dir())
        self.assertTrue((project.root / 'scripts' / 'pyproject.toml').is_file())

    def test_missing_source_dir_yields_no_files(self):
        project = Project.default()
        self.assertEqual(list(project.iter_sources('99_missing')), [])


if __name__ == '__main__':
    unittest.main()
