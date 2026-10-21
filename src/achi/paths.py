"""项目布局：根目录、源码目录与产物路径。

框架把“项目根”视为显式对象，避免各模块各自推导路径：

    Project.default()          # 从当前工作目录向上找含 01_init/ 的项目根
    Project.at(tmp_path)       # 测试或外部工具可指向任意目录

构建状态与临时文件统一放在 ``<项目根>/.data/`` 下：
``build_count`` / ``registry.json`` 是构建状态，``tmp/`` 给测试和以后的一次性文件用。
代码目录不再承载任何构建数据。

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

CODE_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = CODE_DIR.parents[1]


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


def find_project_root(start: Path | None = None) -> Path:
    """从 ``start``（默认 cwd）向上找含 HPL 源码目录的项目根。"""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if any((candidate / subdir).is_dir() for subdir in SOURCE_DIRS):
            return candidate
    return DEFAULT_ROOT


@dataclass(frozen=True, slots=True)
class Project:
    """HPL 项目根目录。"""

    root: Path

    @classmethod
    def at(cls, root: str | Path) -> Project:
        return cls(Path(root).resolve())

    @classmethod
    def default(cls) -> Project:
        """从当前工作目录定位项目根；找不到时退回框架仓库根。"""
        return cls(find_project_root())

    def join(self, *parts: str) -> Path:
        return self.root.joinpath(*parts)

    @property
    def data_dir(self) -> Path:
        """数据目录：``<项目根>/.data``（构建状态与临时文件）。"""
        return self.join('.data')

    @property
    def temp_dir(self) -> Path:
        """临时文件目录：``<项目根>/.data/tmp``。"""
        return self.data_dir / 'tmp'

    @property
    def install_path(self) -> Path:
        return self.join('install.mcfunction')

    @property
    def uninstall_path(self) -> Path:
        return self.join('uninstall.mcfunction')

    @property
    def registry_path(self) -> Path:
        return self.data_dir / 'registry.json'

    @property
    def counter_path(self) -> Path:
        return self.data_dir / 'build_count'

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
