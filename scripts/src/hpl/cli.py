"""命令行入口：``build.py`` 与 ``scripts/check.py`` 的共用实现。"""

from __future__ import annotations

import argparse
import sys

from .builder import BuildFailed, build
from .checks import CheckOptions, CheckReport, check_project
from .errors import Diagnostic, SourceError
from .paths import Project


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """解析构建参数：引用检查默认开启，可独立关闭。"""
    parser = argparse.ArgumentParser(
        prog='build.py',
        description='HPL 构建：.hpl 源码 → install.mcfunction（内含静态检查）')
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


def main(argv: list[str] | None = None) -> int:
    """构建入口。"""
    args = parse_args(argv)
    project = Project.default()
    try:
        result = build(project, options=_options(args))
    except BuildFailed as failure:
        events, functions, forms = failure.registry.counts()
        _print_registry(project, (events, functions, forms))
        diagnostics = failure.diagnostics
        print(f'\n[FAIL] 静态检查发现 {len(diagnostics)} 个错误，构建中止：')
        for diagnostic in diagnostics:
            print(f'  {diagnostic}')
        print()
        return 1
    except SourceError as exc:
        print(f'\n[FAIL] {exc}\n')
        return 1

    events, functions, forms = result.registry.counts()
    _print_registry(project, (events, functions, forms))
    print(f'\nBuilt: {project.install_path}')
    print(f'Size: {len(result.install)} chars, {len(result.install.splitlines())} lines')
    return 0


def _print_group(diagnostics: tuple[Diagnostic, ...]) -> None:
    if not diagnostics:
        print('  [OK] 全部通过')
        return
    print(f'  [FAIL] 发现 {len(diagnostics)} 个问题：')
    for diagnostic in diagnostics:
        print(f'    {diagnostic}')


def check_main(argv: list[str] | None = None) -> int:
    """只做静态检查。"""
    del argv  # 检查入口暂不接受参数，保持与旧脚本一致
    project = Project.default()
    report: CheckReport = check_project(project, CheckOptions())

    print('=' * 60)
    print('HPL 静态检查')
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


if __name__ == '__main__':
    sys.exit(check_main())
