"""HPL 文本处理：字符串/注释扫描、转义与压缩。

所有扫描共享同一个“段”模型：``scan()`` 把文本切成代码、字符串、注释三类
片段，其他工具只在代码片段上工作。这样既避免正则误伤字符串内容，也保证
遮蔽（mask）后的文本与原文字节等长、行号不变。

构建与检查使用的三种文本形态：

* 原文          —— 解析文件头、写回诊断行号
* ``strip_comments`` —— 构建产物，注释被移除（块注释按行保留空行）
* ``mask_*``     —— 检查器，注释/字符串替换为等长空格
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Iterator

from achi.errors import SourceError

_QUOTES = ("'", '"')
_RETURN_STMT_RE = re.compile(r'(?m)^[ \t]*return\b')
_QUOTED_ARG_RE = re.compile(r'"((?:[^"\\]|\\.)*)"')


class SegmentKind(StrEnum):
    CODE = 'code'
    STRING = 'string'
    COMMENT = 'comment'


@dataclass(frozen=True, slots=True)
class Segment:
    """文本中的一段等长区间，``text[start:end]`` 即该段内容。"""

    kind: SegmentKind
    start: int
    end: int


def scan(text: str) -> Iterator[Segment]:
    """切分代码 / 字符串 / 注释。

    单双引号都按字符串处理（HPL 只用单引号，但指令字符串里会出现双引号）；
    字符串内的 ``//``、``/*`` 不算注释；未闭合的字符串吞到文本末尾。
    """
    length = len(text)
    index = 0
    code_start = 0
    while index < length:
        char = text[index]

        if char in _QUOTES:
            if code_start < index:
                yield Segment(SegmentKind.CODE, code_start, index)
            start = index
            index = _skip_string(text, start)
            yield Segment(SegmentKind.STRING, start, index)
            code_start = index
            continue

        if char == '/' and index + 1 < length:
            follower = text[index + 1]
            if follower == '/':
                if code_start < index:
                    yield Segment(SegmentKind.CODE, code_start, index)
                newline = text.find('\n', index + 2)
                end = length if newline == -1 else newline
                yield Segment(SegmentKind.COMMENT, index, end)
                index = code_start = end
                continue
            if follower == '*':
                if code_start < index:
                    yield Segment(SegmentKind.CODE, code_start, index)
                closing = text.find('*/', index + 2)
                end = length if closing == -1 else closing + 2
                yield Segment(SegmentKind.COMMENT, index, end)
                index = code_start = end
                continue

        index += 1

    if code_start < length:
        yield Segment(SegmentKind.CODE, code_start, length)


def _skip_string(text: str, start: int) -> int:
    quote = text[start]
    index = start + 1
    length = len(text)
    while index < length:
        char = text[index]
        if char == '\\':
            index += 2
            continue
        if char == quote:
            return index + 1
        index += 1
    return length


def line_at(text: str, offset: int) -> int:
    return text.count('\n', 0, offset) + 1


def column_at(text: str, offset: int) -> int:
    return offset - text.rfind('\n', 0, offset)


def strip_comments(text: str, path: str = '<source>') -> str:
    """移除 ``//`` 与 ``/* */`` 注释，字符串内部不处理。

    块注释按其中的换行数补回空行，保证去注释后行号不变。
    """
    chunks: list[str] = []
    for segment in scan(text):
        chunk = text[segment.start:segment.end]
        if segment.kind is not SegmentKind.COMMENT:
            chunks.append(chunk)
        elif chunk.startswith('//'):
            continue
        else:
            if not chunk.endswith('*/'):
                raise SourceError(
                    path, '块注释 /* 缺少配对的 */', line_at(text, segment.start))
            chunks.append('\n' * chunk.count('\n'))
    return ''.join(chunks)


def mask(text: str, *, strings: bool = False, comments: bool = True) -> str:
    """把字符串/注释替换为等长空格（换行保留），用于位置不变的扫描。"""
    chars = list(text)
    for segment in scan(text):
        hide = (
            (segment.kind is SegmentKind.STRING and strings)
            or (segment.kind is SegmentKind.COMMENT and comments)
        )
        if not hide:
            continue
        for offset in range(segment.start, segment.end):
            if chars[offset] != '\n':
                chars[offset] = ' '
    return ''.join(chars)


def mask_strings(text: str) -> str:
    return mask(text, strings=True, comments=False)


def mask_comments(text: str) -> str:
    return mask(text, strings=False, comments=True)


def has_return_statement(code: str) -> bool:
    """代码中是否出现行首 ``return``（字符串内不算）。"""
    return _RETURN_STMT_RE.search(mask_strings(code)) is not None


def escape_command(text: str) -> str:
    """转义为可嵌入 MC 指令 ``"..."`` 参数的文本：先反斜杠，再双引号。"""
    return text.replace('\\', '\\\\').replace('"', '\\"')


def quote_command(text: str) -> str:
    """把文本变成一个 MC 指令的双引号字符串参数。"""
    return f'"{escape_command(text)}"'


def unescape_command(text: str) -> str:
    """还原双引号参数内部的文本（不含最外层引号）。"""
    chunks: list[str] = []
    index = 0
    while index < len(text):
        if text[index] == '\\' and index + 1 < len(text):
            index += 1
        chunks.append(text[index])
        index += 1
    return ''.join(chunks)


def escape_hpl_string(text: str) -> str:
    """转义要嵌入 HPL 单引号字面量的文本。"""
    return (
        text.replace('\\', '\\\\')
        .replace("'", "\\'")
        .replace('\n', '\\n')
    )


def escape_multiline_strings(text: str) -> str:
    """把字符串字面量内的物理换行改为 ``\\n`` 转义，其余字符原样保留。"""
    chunks: list[str] = []
    for segment in scan(text):
        chunk = text[segment.start:segment.end]
        chunks.append(
            chunk.replace('\n', '\\n')
            if segment.kind is SegmentKind.STRING
            else chunk
        )
    return ''.join(chunks)


def _compress_body(body: str) -> str:
    lines = (line.strip() for line in body.splitlines())
    return ' | '.join(
        line for line in lines if line and not line.startswith('//'))


def compress(text: str) -> str:
    """压缩指令文本：去空行，把双引号参数内部的多行用 ``|`` 连接。

    必须在 :func:`escape_command` 之后调用——此时参数边界的双引号已是
    ``\\"``，正则才能正确识别 ``"..."``。
    """
    text = '\n'.join(line for line in text.split('\n') if line.strip())
    return _QUOTED_ARG_RE.sub(
        lambda match: '"' + _compress_body(match.group(1)) + '"', text)
