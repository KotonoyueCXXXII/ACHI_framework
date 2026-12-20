"""源文件头、命名推导与目录扫描。"""

from __future__ import annotations

import unittest
from pathlib import Path

from achi.errors import SourceError
from achi.paths import Project
from achi.source import (
    event_name,
    form_name,
    function_name,
    init_name,
    load_source,
)
from tests.support import workspace_tempdir


def header(*lines: str) -> str:
    return '/*\n' + '\n'.join(lines) + '\n*/\n'


class HeaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = workspace_tempdir()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, relative: str, text: str) -> Project:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return Project.at(self.root)

    def test_inline_and_indented_metadata(self):
        project = self.write(
            '04_forms/form.hpl',
            header('Type: long') + 'Title:\n  return 1\n')
        source = load_source(next(project.iter_sources('04_forms')))
        self.assertEqual(source.header.get('type'), 'long')
        self.assertEqual(source.header.line('type'), 2)
        self.assertEqual(source.header.get('name'), '')

    def test_value_on_next_line_is_used(self):
        project = self.write(
            '02_events/a.hpl',
            header('Event:', '  ServerChatEvent') + 'return True\n')
        source = load_source(next(project.iter_sources('02_events')))
        self.assertEqual(source.header.get('event'), 'ServerChatEvent')
        self.assertEqual(source.header.line('event'), 2)

    def test_missing_value_reports_line(self):
        project = self.write('04_forms/bad.hpl', header('Type:') + 'Title:\n')
        source = next(project.iter_sources('04_forms'))
        with self.assertRaises(SourceError) as caught:
            load_source(source)
        self.assertIn('Type: 缺少值', str(caught.exception))
        self.assertIn('bad.hpl(2,1)', str(caught.exception))

    def test_legacy_directive_reported(self):
        project = self.write(
            '03_functions/old.hpl',
            header('Args:') + '@event ServerChatEvent\nreturn True\n')
        source = next(project.iter_sources('03_functions'))
        with self.assertRaises(SourceError) as caught:
            load_source(source)
        self.assertIn('不再使用 @event 指令', str(caught.exception))

    def test_no_header_is_allowed(self):
        project = self.write('03_functions/plain.hpl', 'return True\n')
        source = load_source(next(project.iter_sources('03_functions')))
        self.assertEqual(source.header.values, {})


class NamingTests(unittest.TestCase):
    def setUp(self):
        self.temp = workspace_tempdir()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def source(self, relative: str, text: str = 'return True\n'):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        project = Project.at(self.root)
        subdir, _, rest = relative.partition('/')
        wanted = rest[:-len('.hpl')]
        for ref in project.iter_sources(subdir):
            if ref.relative == wanted:
                return load_source(ref)
        raise AssertionError(f'源文件未找到：{relative}')

    def test_function_name_defaults_to_path(self):
        source = self.source('03_functions/example/hello.hpl')
        self.assertEqual(function_name(source), 'example/hello')

    def test_function_name_can_be_overridden(self):
        source = self.source(
            '03_functions/x.hpl', header('Name:', '  custom') + 'return True\n')
        self.assertEqual(function_name(source), 'custom')

    def test_init_name_defaults_to_filename(self):
        source = self.source('01_init/main.hpl')
        self.assertEqual(init_name(source), 'main')
        source = self.source('01_init/sub/setup.hpl')
        self.assertEqual(init_name(source), 'setup')
        source = self.source(
            '01_init/setup.hpl', header('Name:', '  boot') + 'return True\n')
        self.assertEqual(init_name(source), 'boot')

    def test_event_name_defaults_to_filename(self):
        source = self.source('02_events/00_tick_clock.hpl')
        self.assertEqual(event_name(source), '00_tick_clock')

    def test_form_name_is_path_or_name_override(self):
        source = self.source('04_forms/admin/panel.hpl')
        self.assertEqual(form_name(source), 'admin/panel')
        source = self.source(
            '04_forms/named.hpl', header('Type: long', 'Name: x') + 'Title:\n')
        self.assertEqual(form_name(source), 'x')

    def test_iter_sources_sorted_by_relative_path(self):
        for relative in ('03_functions/z.hpl', '03_functions/a/b.hpl',
                         '03_functions/a.hpl'):
            self.source(relative)
        names = [ref.relative for ref in Project.at(self.root).iter_sources(
            '03_functions')]
        self.assertEqual(names, ['a', 'a/b', 'z'])


if __name__ == '__main__':
    unittest.main()
