"""测试辅助：定位仓库、复制源码、加载文档目录。"""

from __future__ import annotations

import atexit
import itertools
import os
import shutil
from pathlib import Path

from achi.api import load_catalog
from achi.build.builder import BuildInfo
from achi.events import load_event_names
from achi.paths import Project

ROOT = Path(__file__).resolve().parents[1]
TEMP_ROOT = ROOT / '.data' / 'tmp'
SOURCE_DIRS = ('01_init', '02_events', '03_functions', '04_forms')
FIXED_BUILD_INFO = BuildInfo(1, '2026-10-20 00:32:23')


def _cleanup_temp_root() -> None:
    """测试结束后移除空的 ``.data/tmp``，构建状态仍留在 ``.data/``。"""
    try:
        TEMP_ROOT.rmdir()
    except OSError:
        pass


atexit.register(_cleanup_temp_root)

_SEQUENCE = itertools.count()


class WorkspaceTemp:
    """与 ``TemporaryDirectory`` 同名接口，但用普通 mkdir 创建。

    DSH 沙箱下 ``tempfile`` 创建的目录不可再写入，因此测试临时目录统一
    放在仓库内的 ``.data/tmp/``（随 ``.data/`` 一起忽略）。
    """

    def __init__(self, path: Path):
        self.path = path

    @property
    def name(self) -> str:
        return str(self.path)

    def cleanup(self) -> None:
        shutil.rmtree(self.path, ignore_errors=True)


def workspace_tempdir() -> WorkspaceTemp:
    TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    path = TEMP_ROOT / f'tmp-{os.getpid()}-{next(_SEQUENCE)}'
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)
    path.mkdir()
    return WorkspaceTemp(path)


def api_catalog():
    return load_catalog(ROOT / 'LANGUAGE')


def event_catalog():
    return load_event_names(ROOT)


def make_project(destination: Path, files: dict[str, str]) -> Project:
    for relative, text in files.items():
        path = destination / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    return Project.at(destination)


def copy_framework_sources(destination: Path) -> Project:
    for subdir in SOURCE_DIRS:
        shutil.copytree(ROOT / subdir, destination / subdir)
    return Project.at(destination)
