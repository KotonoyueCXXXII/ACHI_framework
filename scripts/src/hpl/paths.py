"""项目布局：根目录、源码目录与产物路径。

框架把"项目根"视为显式对象，避免各模块各自推导路径：

    Project.default()          # 以本包所在仓库为根（CLI 使用）
    Project.at(tmp_path)       # 测试或外部工具可指向任意目录

``iter_sources()`` 的返回顺序与旧版 ``iter_hpl()`` 一致：按相对路径排序。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

SOURCE_DIRS = ('01_init', '02_events', '03_functions', '04_forms')

INIT_DIR = SOURCE_DIRS[0]
EVENT_DIR = SOURCE_DIRS[1]
FUNCTION_DIR = SOURCE_DIRS[2]
FORM_DIR = SOURCE_DIRS[3]


@dataclass(frozen=True, slots=True)
class SourceRef:
    """一个源文件的定位信息。"""

    subdir: str
    relative: str
    path: Path

    @property
    def display(self) -> str:
        """problem matcher 中使用的相对路径，例如 ``02_events/chat.hpl``。"""
        return f'{self.subdir}/{self.relative}.hpl'

    @property
    def stem(self) -> str:
        """文件名（不含目录与后缀），例如 ``chat``。"""
        return self.relative.rsplit('/', 1)[-1]


def _find_project_root(start: Path) -> Path:
    """从包位置向上找项目根（含 pyproject.toml 或 01_init/ 的目录）。"""
    for candidate in start.parents:
        if ((candidate / 'pyproject.toml').is_file()
                or (candidate / '01_init').is_dir()):
            return candidate
    return start.parents[3]


@dataclass(frozen=True, slots=True)
class Project:
    """HPL 项目根目录。"""

    root: Path

    @classmethod
    def at(cls, root: str | Path) -> Project:
        return cls(Path(root).resolve())

    @classmethod
    def default(cls) -> Project:
        """框架自身仓库根目录（``scripts/src/hpl/`` 向上定位）。"""
        return cls(_find_project_root(Path(__file__).resolve()))

    def join(self, *parts: str) -> Path:
        return self.root.joinpath(*parts)

    @property
    def install_path(self) -> Path:
        return self.join('install.mcfunction')

    @property
    def uninstall_path(self) -> Path:
        return self.join('uninstall.mcfunction')

    @property
    def registry_path(self) -> Path:
        return self.join('.build_registry.json')

    @property
    def counter_path(self) -> Path:
        return self.join('.build_count')

    def source_dir(self, subdir: str) -> Path:
        return self.join(subdir)

    def iter_sources(self, subdir: str) -> Iterator[SourceRef]:
        """按相对路径排序列出 ``subdir`` 下的 ``.hpl`` 文件。"""
        directory = self.source_dir(subdir)
        if not directory.is_dir():
            return
        refs = (
            SourceRef(
                subdir=subdir,
                relative=path.relative_to(directory).with_suffix('').as_posix(),
                path=path,
            )
            for path in directory.rglob('*.hpl')
            if path.is_file()
        )
        yield from sorted(refs, key=lambda ref: (ref.relative, str(ref.path)))

    def list_sources(self, subdir: str) -> list[SourceRef]:
        return list(self.iter_sources(subdir))
