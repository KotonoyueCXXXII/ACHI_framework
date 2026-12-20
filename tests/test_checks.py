"""静态检查编排：错误能否被发现、正常项目是否零误报。"""

from __future__ import annotations

import unittest
from pathlib import Path

from achi.checks import CheckOptions, check_project
from tests.support import (
    api_catalog,
    copy_framework_sources,
    event_catalog,
    make_project,
    workspace_tempdir,
)

HEADER = '/*\n{}\n*/\n'


def header(*lines: str) -> str:
    return HEADER.format('\n'.join(lines))


class CheckFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = workspace_tempdir()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def check(self, files: dict[str, str]):
        project = make_project(self.root, files)
        return check_project(
            project, CheckOptions(),
            api_catalog=api_catalog(), event_catalog=event_catalog(),
        )

    def rendered(self, report) -> str:
        return '\n'.join(str(d) for d in report.diagnostics())

    def test_framework_sources_are_clean(self):
        project = copy_framework_sources(self.root)
        report = check_project(
            project, CheckOptions(),
            api_catalog=api_catalog(), event_catalog=event_catalog(),
        )
        self.assertEqual(report.diagnostics(), [])

    def test_unknown_event(self):
        report = self.check({
            '02_events/bad.hpl': header('Event:', '  NotARealEvent')
            + 'return True\n',
        })
        self.assertIn('未知事件 NotARealEvent', self.rendered(report))

    def test_api_type_and_variable_errors(self):
        report = self.check({
            '03_functions/broken.hpl': header('Args:', '  无。') + (
                'x = {func, mapz.new(False)}\n'
                "y = {func, strings.replace('a', 1, 'b')}\n"
                'z = nope + 1\n'
                'return True\n'
            ),
        })
        text = self.rendered(report)
        self.assertIn('接口 mapz.new 不存在', text)
        self.assertIn('应为 Str，实际是 Int', text)
        self.assertIn("变量 'nope' 在使用前未赋值", text)

    def test_form_property_and_ref_errors(self):
        body = (
            'Title:\n  return 1\n'
            'Label:\n  Label:\n    return \'说明\'\n'
            'Button:\n  Text:\n    return \'a\'\n'
            'Button:\n  Text:\n    return \'b\'\n'
            'OnSubmit:\n  if {ref, bool, 2}:\n    return True\n  fi\n'
            '  return True\n'
        )
        report = self.check({
            '04_forms/form.hpl': header('Type:', '  long') + body,
        })
        text = self.rendered(report)
        self.assertIn('该属性应返回 Str', text)
        self.assertIn('索引越界（本表单共 2 个按钮）', text)

    def test_unknown_form_type(self):
        report = self.check({
            '04_forms/weird.hpl': header('Type:', '  weird') + 'Title:\n  return 1\n',
        })
        self.assertIn('未知表单类型 weird', self.rendered(report))

    def test_parse_errors_land_in_syntax_group(self):
        report = self.check({
            '03_functions/syntax.hpl': header('Args:', '  无。')
            + 'if x: | return True\n',
        })
        group = next(
            group for group in report.groups if group.title == '检查 HPL 语法')
        self.assertIn('if 语句缺少结束标记 fi', '\n'.join(
            str(d) for d in group.diagnostics))

    def test_duplicate_function_name(self):
        report = self.check({
            '03_functions/a.hpl': header('Name:', '  same') + 'return True\n',
            '03_functions/b.hpl': header('Name:', '  same') + 'return True\n',
        })
        self.assertIn("函数名 'same' 重复", self.rendered(report))

    def test_unknown_function_call_reference(self):
        report = self.check({
            '03_functions/a.hpl': header('Args:', '  无。')
            + "_ = {func, function.call('missing/func')}\nreturn True\n",
        })
        self.assertIn("函数 'missing/func' 不存在", self.rendered(report))

    def test_unknown_form_reference(self):
        report = self.check({
            '03_functions/a.hpl': header('Args:', '  无。')
            + "_ = {command, 'customform show @s ~ ~ ~ @s \"missing\"'}\n"
              'return True\n',
        })
        self.assertIn("表单 'missing' 不存在", self.rendered(report))

    def test_form_reference_template_placeholder_is_not_a_form_name(self):
        report = self.check({
            '03_functions/a.hpl': header('Args:', '  无。')
            + "SHOW = 'customform show @s ~ ~ ~ @s \"{0}\"'\n"
              'return True\n',
        })
        self.assertNotIn('不存在', self.rendered(report))


if __name__ == '__main__':
    unittest.main()
