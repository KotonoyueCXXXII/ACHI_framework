"""命令行入口：``achi [build|check|test]``。"""

from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path

from achi.build.builder import BuildFailed, build
from achi.checks import CheckOptions, CheckReport, check_project
from achi.errors import Diagnostic, SourceError
from achi.paths import Project

COMMANDS = ('build', 'check', 'test')


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """解析构建参数：引用检查默认开启，可独立关闭。"""
    parser = argparse.ArgumentParser(
        prog='achi',
        description='Achi：HPL 构建工具，.hpl 源码 → install.mcfunction（内含静态检查）',
        epilog='子命令：check（只检查）、test（运行测试）；默认执行构建。')
    parser.add_argument(
        '--check-func-refs', action=argparse.BooleanOptionalAction, default=True,
        help='校验 function.call 的目标函数是否存在（默认开启；'
             '--no-check-func-refs 关闭）')
    parser.add_argument(
        '--check-form-refs', action=argparse.BooleanOptionalAction, default=True,
        help='校验 customform show 引用的表单是否存在（默认开启；'
             '--no-check-form-refs 关闭）')
    parser.add_argument(
        '--check-syntax', action=argparse.BooleanOptionalAction, default=True,
        help='校验 HPL 语法结构（默认开启；--no-check-syntax 关闭）')
    parser.add_argument(
        '--check-api', action=argparse.BooleanOptionalAction, default=True,
        help='校验 {func, ...} 的接口名与参数个数（默认开启；--no-check-api 关闭）')
    parser.add_argument(
        '--check-types', action=argparse.BooleanOptionalAction, default=True,
        help='校验 HPL 表达式的静态类型（默认开启；--no-check-types 关闭）')
    return parser.parse_args(argv)


def _options(args: argparse.Namespace) -> CheckOptions:
    return CheckOptions(
        func_refs=args.check_func_refs,
        form_refs=args.check_form_refs,
        syntax=args.check_syntax,
        api=args.check_api,
        types=args.check_types,
    )


def _print_registry(project: Project, counts: tuple[int, int, int]) -> None:
    events, functions, forms = counts
    print(f'Registry: {events} events, {functions} functions, {forms} forms')
    print(f'Uninstall: {project.uninstall_path}')


def build_main(argv: list[str] | None = None) -> int:
    """构建入口。"""
    args = parse_args(argv)
    project = Project.default()
    try:
        result = build(project, options=_options(args))
    except BuildFailed as failure:
        _print_registry(project, failure.registry.counts())
        diagnostics = failure.diagnostics
        print(f'\n[FAIL] 静态检查发现 {len(diagnostics)} 个错误，构建中止：')
        for diagnostic in diagnostics:
            print(f'  {diagnostic}')
        print()
        return 1
    except SourceError as exc:
        print(f'\n[FAIL] {exc}\n')
        return 1

    _print_registry(project, result.registry.counts())
    print(f'\nBuilt: {project.install_path}')
    print(f'Size: {len(result.install)} chars, '
          f'{len(result.install.splitlines())} lines')
    return 0


def _print_group(diagnostics: tuple[Diagnostic, ...]) -> None:
    if not diagnostics:
        print('  [OK] 全部通过')
        return
    print(f'  [FAIL] 发现 {len(diagnostics)} 个问题：')
    for diagnostic in diagnostics:
        print(f'    {diagnostic}')


def check_main() -> int:
    """只做静态检查。"""
    project = Project.default()
    report: CheckReport = check_project(project, CheckOptions())

    print('=' * 60)
    print('Achi 静态检查')
    print('=' * 60)

    total = len(report.groups)
    for index, group in enumerate(report.groups, 1):
        print(f'\n[{index}/{total}] {group.title}...')
        _print_group(group.diagnostics)
        if index == 1:
            counts = report.index
            print(f'    （函数 {len(counts.functions)} / '
                  f'表单 {len(counts.forms)} / '
                  f'侦听器 {len(counts.events)}）')

    diagnostics = report.diagnostics()
    print('\n' + '=' * 60)
    if diagnostics:
        print(f'[FAIL] 检查完毕：{len(diagnostics)} 个错误')
        return 1
    print('[OK] 检查完毕：全部通过')
    return 0


def test_main() -> int:
    """运行仓库根 ``tests/`` 下的 unittest（面向源码仓库，非发布用途）。"""
    repo = Path(__file__).resolve().parents[3]
    tests = repo / 'tests'
    if not tests.is_dir():
        print(f'[FAIL] 找不到测试目录：{tests}', file=sys.stderr)
        return 2
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    suite = unittest.defaultTestLoader.discover(
        str(tests), top_level_dir=str(repo))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def split_command(argv: list[str]) -> tuple[str, list[str]]:
    """把 ``check`` / ``test`` 子命令与构建参数分开（默认 build）。"""
    if argv and argv[0] in COMMANDS:
        return argv[0], argv[1:]
    return 'build', argv


def main(argv: list[str] | None = None) -> int:
    """``achi`` 的总入口。"""
    argv = list(sys.argv[1:] if argv is None else argv)
    command, rest = split_command(argv)
    if command in ('check', 'test'):
        if rest:
            print(f'用法：achi {command}', file=sys.stderr)
            return 2
        return check_main() if command == 'check' else test_main()
    return build_main(rest)


if __name__ == '__main__':
    sys.exit(main())
