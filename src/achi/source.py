"""源文件模型：文件头元数据、正文与注册名推导。

一个 ``.hpl`` 文件对应一个注册项。注册信息写在文件开头的块注释里
（``Type:`` / ``Event:`` / ``Name:``），值可以写在键的下一行缩进处，
与 ``Args:`` / ``Returns:`` 的排版一致。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Iterator, Mapping

from achi.errors import SourceError
from achi.paths import SourceRef

META_RE = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*?)\s*$')
META_KEYS = frozenset({'type', 'event', 'name'})

# 事件文件名前缀：只用于控制注册顺序，不进入侦听器名（00_tick_driver -> tick_driver）
EVENT_ORDER_PREFIX_RE = re.compile(r'^\d+_')

# 已废弃的 @ 指令：出现时给出迁移提示
LEGACY_DIRECTIVE_RE = re.compile(
    r'^@(form|event|name|desc|sub|args|ret|call)\b', re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class Header:
    """文件头元数据及其行号。"""

    values: Mapping[str, str]
    lines: Mapping[str, int]

    def get(self, key: str, default: str = '') -> str:
        return self.values.get(key, default)

    def line(self, key: str, default: int = 1) -> int:
        return self.lines.get(key, default)


@dataclass(frozen=True, slots=True)
class SourceFile:
    """已解析的源文件；正文行号即下标 + 1。"""

    ref: SourceRef
    raw: str
    header: Header
    body: tuple[str, ...]

    @property
    def display(self) -> str:
        return self.ref.display

    @property
    def text(self) -> str:
        return '\n'.join(self.body)

    def body_line(self, index: int) -> int:
        return index + 1


def read_source(path: Path) -> str:
    """读取 ``.hpl`` 源文件（跳过 BOM，统一换行）。"""
    with path.open('r', encoding='utf-8-sig') as handle:
        return handle.read()


def extract_meta(raw: str, path: str = '<source>') -> Header:
    """从文件开头的块注释提取元数据。"""
    values: dict[str, str] = {}
    lines: dict[str, int] = {}

    stripped = raw.lstrip('\ufeff \t\r\n')
    if not stripped.startswith('/*'):
        return Header(MappingProxyType(values), MappingProxyType(lines))
    closing = stripped.find('*/')
    if closing == -1:
        raise SourceError(path, '块注释 /* 缺少配对的 */')

    base_line = raw[:len(raw) - len(stripped)].count('\n') + 1
    comment_lines = stripped[:closing].split('\n')
    pending_value = ''

    for offset, line in enumerate(comment_lines):
        match = META_RE.match(line)
        if match:
            key = match.group(1).lower()
            if key not in META_KEYS:
                continue
            value = match.group(2)
            if not value:
                # 值写在下一行并缩进（与 Args: / Returns: 同一风格）
                for following in comment_lines[offset + 1:]:
                    if not following.strip():
                        continue
                    if not following[:1].isspace():
                        break
                    value = following.strip()
                    break
            if not value:
                raise SourceError(
                    path,
                    f'{key.capitalize()}: 缺少值（值写在下一行并缩进）',
                    line=base_line + offset,
                )
            values[key] = value
            lines[key] = base_line + offset

    return Header(MappingProxyType(values), MappingProxyType(lines))


def _parse_body(raw: str, path: str) -> Iterator[str]:
    for lineno, line in enumerate(raw.split('\n'), 1):
        match = LEGACY_DIRECTIVE_RE.match(line.strip())
        if match:
            raise SourceError(
                path,
                f'不再使用 @{match.group(1)} 指令，'
                '注册信息请写进文件开头的块注释（Type / Event / Name）',
                line=lineno,
            )
        yield line


def load_source(ref: SourceRef) -> SourceFile:
    raw = read_source(ref.path)
    return SourceFile(
        ref=ref,
        raw=raw,
        header=extract_meta(raw, ref.display),
        body=tuple(_parse_body(raw, ref.display)),
    )


def function_name(source: SourceFile) -> str:
    """函数注册名：``Name:`` 优先，否则按路径。"""
    return source.header.get('name') or source.ref.relative


def init_name(source: SourceFile) -> str:
    """初始化函数注册名：自动补 ``init/`` 前缀。"""
    name = source.header.get('name') or source.ref.relative
    return name if name.startswith('init/') else f'init/{name}'


def form_name(source: SourceFile) -> str:
    """表单注册名：恒由路径决定，不允许 ``Name:`` 覆盖。"""
    if source.header.get('name'):
        raise SourceError(
            source.display,
            '表单名由路径决定，不支持 Name:'
            '（注册名 = 04_forms/ 下的相对路径，要改名请改文件名）',
            line=source.header.line('name'),
        )
    return source.ref.relative


def event_name(source: SourceFile) -> str:
    """事件侦听器名：``Name:`` 优先，否则去点 ``NN_`` 排序前缀。"""
    return (source.header.get('name')
            or EVENT_ORDER_PREFIX_RE.sub('', source.ref.stem))
