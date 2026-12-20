"""跨文件引用检查：``function.call`` 目标。"""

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
