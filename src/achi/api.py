"""内置接口目录：从 ``LANGUAGE/04*.md`` 的签名表生成。

文档把签名写成 Markdown 表格：

    | `deref` | 解引用句柄 | `object.deref(ptr: Ptr[Any]) -> Raw` |

本模块解析其中的函数名、参数（必选/可选/可变）与返回类型，供
“接口是否存在”“参数个数”“参数类型”三项检查使用。签名表即穷举，
未列出的接口一律视为不存在——与文档约定一致。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from achi.lang.types import Type, parse_type

DOC_FILES = ('04a_python_api.md', '04b_modsdk_api.md', '04c_internal_api.md')

_HEADING_RE = re.compile(r'^##\s+([A-Za-z_][A-Za-z0-9_]*)\s*$')
_CELL_NAME_RE = re.compile(r'^`([A-Za-z_][A-Za-z0-9_]*)`')
_ALIAS_RE = re.compile(r'别名\s*`([^`]+)`')
_SIGNATURE_RE = re.compile(
    r'^(?P<qualified>[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?)'
    r'\((?P<params>.*)\)\s*->\s*(?P<returns>.+)$')


@dataclass(frozen=True, slots=True)
class Param:
    name: str
    type: Type
    optional: bool = False
    variadic: bool = False


@dataclass(frozen=True, slots=True)
class Signature:
    module: str | None
    name: str
    params: tuple[Param, ...]
    returns: Type

    @property
    def required_count(self) -> int:
        return sum(1 for param in self.params if not param.optional
                   and not param.variadic)

    @property
    def variadic(self) -> bool:
        return any(param.variadic for param in self.params)

    @property
    def display(self) -> str:
        parts = []
        for param in self.params:
            prefix = '*' if param.variadic else ''
            default = ' = ...' if param.optional else ''
            parts.append(f'{prefix}{param.name}: {param.type}{default}')
        return f'{self.qualified_name}({", ".join(parts)}) -> {self.returns}'

    @property
    def qualified_name(self) -> str:
        return f'{self.module}.{self.name}' if self.module else self.name


def _split_top_level(text: str, separator: str = ',') -> list[str]:
    parts: list[str] = []
    depth = 0
    start = 0
    for index, char in enumerate(text):
        if char in '([':
            depth += 1
        elif char in ')]':
            depth -= 1
        elif char == separator and depth == 0:
            parts.append(text[start:index])
            start = index + 1
    parts.append(text[start:])
    return [part.strip() for part in parts if part.strip()]


def _split_default(text: str) -> tuple[str, str | None]:
    depth = 0
    for index, char in enumerate(text):
        if char in '([':
            depth += 1
        elif char in ')]':
            depth -= 1
        elif char == '=' and depth == 0:
            return text[:index].strip(), text[index + 1:].strip()
    return text.strip(), None


def _parse_param(text: str) -> Param:
    variadic = text.startswith('*')
    if variadic:
        text = text[1:].strip()
    declaration, default = _split_default(text)
    name, _, type_text = declaration.partition(':')
    if not type_text:
        raise ValueError(f'参数缺少类型：{text}')
    return Param(
        name=name.strip(),
        type=parse_type(type_text),
        optional=default is not None,
        variadic=variadic,
    )


def parse_signature(text: str, module: str | None) -> Signature:
    match = _SIGNATURE_RE.match(text.strip())
    if not match:
        raise ValueError(f'无法解析签名：{text}')
    qualified = match.group('qualified')
    owner, _, name = qualified.rpartition('.')
    params_text = match.group('params').strip()
    params = tuple(
        _parse_param(part) for part in _split_top_level(params_text, ',')
    ) if params_text else ()
    return Signature(
        module=owner or module,
        name=name,
        params=params,
        returns=parse_type(match.group('returns').strip()),
    )


@dataclass(frozen=True, slots=True)
class ApiCatalog:
    functions: dict[str, Signature]
    modules: frozenset[str]
    skipped: tuple[str, ...] = ()

    def lookup(self, module: str | None, name: str) -> Signature | None:
        key = f'{module}.{name}' if module else name
        return self.functions.get(key)

    def qualified_names(self) -> Iterable[str]:
        return self.functions.keys()


def _iter_rows(path: Path) -> Iterable[tuple[int, str, str, str]]:
    """产出 ``(行号, 当前模块, 名称单元格, 签名单元格)``。"""
    module: str | None = None
    with path.open('r', encoding='utf-8') as handle:
        for lineno, line in enumerate(handle, 1):
            heading = _HEADING_RE.match(line.rstrip('\n'))
            if heading:
                module = heading.group(1)
                continue
            if not line.startswith('|'):
                continue
            cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
            if len(cells) < 3:
                continue
            yield lineno, module or '', cells[0], cells[-1]


def load_catalog(
    language_dir: Path, doc_files: Iterable[str] = DOC_FILES,
) -> ApiCatalog:
    functions: dict[str, Signature] = {}
    modules: set[str] = set()
    skipped: list[str] = []

    for filename in doc_files:
        path = language_dir / filename
        if not path.exists():
            continue
        for lineno, module, name_cell, signature_cell in _iter_rows(path):
            name_match = _CELL_NAME_RE.match(name_cell)
            if not name_match:
                continue
            if '->' not in signature_cell or '(' not in signature_cell:
                continue
            signature_text = signature_cell.strip('`').strip()
            try:
                signature = parse_signature(signature_text, module or None)
            except ValueError as exc:
                skipped.append(f'{filename}:{lineno}: {exc}')
                continue
            functions[signature.qualified_name] = signature
            if signature.module:
                modules.add(signature.module)

            primary = name_match.group(1)
            for alias in set(_ALIAS_RE.findall(name_cell)):
                functions.setdefault(alias, signature)
                if signature.module:
                    functions.setdefault(f'{signature.module}.{alias}', signature)
            if not _ALIAS_RE.search(name_cell) and primary != signature.name:
                functions.setdefault(primary, signature)

    return ApiCatalog(functions, frozenset(modules), tuple(skipped))


@lru_cache(maxsize=4)
def default_catalog(project_root: str) -> ApiCatalog:
    return load_catalog(Path(project_root) / 'LANGUAGE')
