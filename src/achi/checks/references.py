"""跨文件引用检查：``function.call`` 目标与 ``customform show`` 表单。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from achi.errors import Diagnostic
from achi.paths import SOURCE_DIRS, Project
from achi.source import read_source
from achi.text import column_at, line_at, mask_comments

# 排除目录（相对于项目根目录，仅跳过“调用扫描”，其函数名仍视为有效）
EXCLUDED_SUBDIRS = frozenset({'03_functions/test'})

CALL_RE = re.compile(r"function\.call\('([^']+)'")

# customform show <executor> <x> <y> <z> <player> <name> / customform add <name>
# 表单名可能被双引号包裹（含 / 的注册名必须引号），故捕获组 1 记录引号、组 2 记名字
FORM_SHOW_RE = re.compile(
    r'customform\s+show\s+(?:\S+\s+){5}("?)([^\s"\']+)\1')
FORM_ADD_RE = re.compile(r'customform\s+add\s+("?)([^\s"\']+)\1')


def iter_scanned_sources(
    project: Project, subdirs: Iterable[str] = SOURCE_DIRS,
) -> Iterable[tuple[str, Path]]:
    """遍历参与“引用扫描”的源文件，跳过 ``EXCLUDED_SUBDIRS``。"""
    for subdir in subdirs:
        for ref in project.iter_sources(subdir):
            display = ref.display
            if any(display == excluded or display.startswith(f'{excluded}/')
                   for excluded in EXCLUDED_SUBDIRS):
                continue
            yield display, ref.path


def _locate(text: str, offset: int) -> tuple[int, int]:
    return line_at(text, offset), column_at(text, offset)


def check_function_calls(
    project: Project, valid_functions: set[str],
) -> list[Diagnostic]:
    """检查所有 ``function.call`` 的目标函数是否存在。"""
    errors: list[Diagnostic] = []
    for display, path in iter_scanned_sources(project):
        text = mask_comments(read_source(path))
        for match in CALL_RE.finditer(text):
            name = match.group(1)
            if name in valid_functions:
                continue
            line, column = _locate(text, match.start(1))
            errors.append(Diagnostic(
                display, f"函数 '{name}' 不存在", line, column))
    return errors


def check_form_refs(
    project: Project, valid_forms: set[str],
) -> list[Diagnostic]:
    """检查所有 ``customform show`` 引用的表单是否存在。

    运行时建表（同文件内由 ``customform add`` 注册的表单）一并算作已知，
    避免把制表器形态误报为缺失。
    """
    errors: list[Diagnostic] = []
    for display, path in iter_scanned_sources(project):
        text = mask_comments(read_source(path))
        known = set(valid_forms)
        known.update(match.group(2) for match in FORM_ADD_RE.finditer(text))
        for match in FORM_SHOW_RE.finditer(text):
            name = match.group(2)
            if '{' in name or '}' in name:
                continue  # strings.format 等模板里的占位符，不是表单名
            if name in known:
                continue
            line, column = _locate(text, match.start(2))
            errors.append(Diagnostic(
                display, f"表单 '{name}' 不存在", line, column))
    return errors
