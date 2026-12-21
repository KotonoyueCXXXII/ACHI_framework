"""HPL 语言检查：语法结构、接口调用与静态类型。

普通源文件（init / 事件 / 函数）整体解析；表单按“属性块 / 回调块”分别
解析。表单的元素级 OnSubmit 会按顺序拼进全局 OnSubmit，因此变量环境在
这些块之间累积——与运行时拼接后的代码一致。

诊断位置：表单代码块在文件里是缩进的，块内的行号会加回块起始行。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from achi.api import ApiCatalog, default_catalog
from achi.errors import Diagnostic, SourceError
from achi.forms import CodeBlock, parse_form_doc, parse_kind
from achi.lang.ast import Program
from achi.lang.infer import (
    CATEGORY_API,
    CATEGORY_SYNTAX,
    CATEGORY_TYPE,
    InferenceResult,
    infer_program,
)
from achi.lang.parser import parse
from achi.lang.types import (
    ANY,
    BOOL,
    FLOAT,
    INT,
    STR,
    Type,
    definitely_incompatible,
)
from achi.build.manifest import Manifest
from achi.paths import EVENT_DIR, FUNCTION_DIR
from achi.source import SourceFile
from achi.text import strip_comments

TOP_PROPERTY_TYPES: Mapping[str, Type] = {
    'title': STR,
    'content': STR,
    'button1': STR,
    'button2': STR,
}

TEXT_PROPERTIES = frozenset({
    'text', 'label', 'header', 'icon', 'placeholder', 'tooltip', 'option',
})
DEFAULT_PROPERTY_TYPES: Mapping[str, Type] = {
    'input': STR, 'toggle': BOOL, 'dropdown': INT,
    'slider': FLOAT, 'stepslider': INT,
}


@dataclass(frozen=True, slots=True)
class LanguageReport:
    syntax: tuple[Diagnostic, ...] = ()
    api: tuple[Diagnostic, ...] = ()
    types: tuple[Diagnostic, ...] = ()

    @property
    def diagnostics(self) -> tuple[Diagnostic, ...]:
        return self.syntax + self.api + self.types


@dataclass(slots=True)
class _Collector:
    syntax: list[Diagnostic] = field(default_factory=list)
    api: list[Diagnostic] = field(default_factory=list)
    types: list[Diagnostic] = field(default_factory=list)

    def add(self, diagnostics: tuple[Diagnostic, ...], offset_line: int = 0) -> None:
        for diagnostic in diagnostics:
            shifted = Diagnostic(
                diagnostic.path, diagnostic.message,
                diagnostic.line + offset_line, diagnostic.column,
                diagnostic.category,
            )
            if diagnostic.category == CATEGORY_SYNTAX:
                self.syntax.append(shifted)
            elif diagnostic.category == CATEGORY_API:
                self.api.append(shifted)
            else:
                self.types.append(shifted)

    def report(self, error: SourceError, offset_line: int = 0) -> None:
        diagnostic = error.diagnostic
        self.syntax.append(Diagnostic(
            diagnostic.path, diagnostic.message,
            diagnostic.line + offset_line, diagnostic.column,
        ))


def analyze_language(
    manifest: Manifest, catalog: ApiCatalog | None = None,
) -> LanguageReport:
    catalog = catalog or default_catalog(str(manifest.project.root))
    collector = _Collector()

    for source in manifest.init + manifest.events + manifest.functions:
        _analyze_source(source, catalog, collector)
    for source in manifest.forms:
        _analyze_form(source, catalog, collector)

    return LanguageReport(
        syntax=tuple(collector.syntax),
        api=tuple(collector.api) if catalog.functions else (),
        types=tuple(collector.types),
    )


def _predefined(source: SourceFile) -> dict[str, Type]:
    if source.ref.subdir in (EVENT_DIR, FUNCTION_DIR):
        return {'args': ANY}
    return {}


def _parse_source(source: SourceFile, collector: _Collector) -> Program | None:
    try:
        return parse(source.text, source.display)
    except SourceError as exc:
        collector.report(exc)
        return None


def _analyze_source(
    source: SourceFile, catalog: ApiCatalog, collector: _Collector,
) -> None:
    program = _parse_source(source, collector)
    if program is None:
        return
    result = infer_program(
        program, catalog, source.display, source.text,
        predefined=_predefined(source),
    )
    collector.add(result.diagnostics)


def _analyze_form(
    source: SourceFile, catalog: ApiCatalog, collector: _Collector,
) -> None:
    kind_value = source.header.get('type')
    if not kind_value:
        return
    try:
        parse_kind(kind_value, source.display)
        document_text = strip_comments(source.text, source.display).strip()
        document = parse_form_doc(document_text, source.display)
    except SourceError:
        return  # 表单文档错误由 form_docs 检查报告

    for key in TOP_PROPERTY_TYPES:
        block = document.top.get(key)
        if block is not None:
            _analyze_block(
                block, catalog, collector, source, expected=TOP_PROPERTY_TYPES[key])

    for element in document.elements:
        for prop, blocks in element.props.items():
            if prop in ('onselect', 'onsubmit'):
                continue
            expected = _property_type(element.type, prop)
            for block in blocks:
                _analyze_block(
                    block, catalog, collector, source, expected=expected)

    shared_env: dict[str, Type] = {}
    for element in document.elements:
        for block in element.props.get('onsubmit', []):
            block_env = dict(shared_env)
            block_env['arg'] = DEFAULT_PROPERTY_TYPES.get(element.type, ANY)
            result = _analyze_block(
                block, catalog, collector, source,
                allow_ref=True, env=block_env)
            shared_env.update(result.env)

    for element in document.elements:
        for block in element.props.get('onselect', []):
            _analyze_block(
                block, catalog, collector, source,
                allow_ref=True, env=shared_env)

    submit = document.top.get('onsubmit')
    if submit is not None:
        _analyze_block(
            submit, catalog, collector, source,
            allow_ref=True, env=shared_env)

    cancel = document.top.get('oncancel')
    if cancel is not None:
        _analyze_block(cancel, catalog, collector, source, allow_ref=True)

    error = document.top.get('onerror')
    if error is not None:
        _analyze_block(
            error, catalog, collector, source,
            allow_ref=True, predefined={'error': STR})


def _property_type(element_type: str, prop: str) -> Type | None:
    if prop in TEXT_PROPERTIES:
        return STR
    if prop == 'default':
        return DEFAULT_PROPERTY_TYPES.get(element_type)
    if prop in ('min', 'max'):
        return FLOAT
    if prop == 'step':
        return STR if element_type == 'stepslider' else FLOAT
    return None


def _analyze_block(
    block: CodeBlock,
    catalog: ApiCatalog,
    collector: _Collector,
    source: SourceFile,
    *,
    expected: Type | None = None,
    allow_ref: bool = False,
    predefined: Mapping[str, Type] | None = None,
    env: Mapping[str, Type] | None = None,
) -> InferenceResult:
    text = '\n'.join(line.strip() for line in block.lines if line.strip())
    empty = InferenceResult({}, (), (), None)
    if not text:
        return empty

    offset = block.line - 1
    try:
        program = parse(text, source.display)
    except SourceError as exc:
        collector.report(exc, offset)
        return empty

    result = infer_program(
        program, catalog, source.display, text,
        allow_ref=allow_ref, predefined=predefined, env=env,
    )
    collector.add(result.diagnostics, offset)

    if expected is None:
        return result
    for return_offset, return_type in result.returns:
        if not definitely_incompatible(expected, return_type):
            continue
        line, column = _locate(text, return_offset)
        collector.types.append(Diagnostic(
            source.display,
            f'该属性应返回 {expected}，实际返回 {return_type}',
            line + offset, column, CATEGORY_TYPE,
        ))
    if not result.returns and result.last_statement_type is not None:
        if definitely_incompatible(expected, result.last_statement_type):
            collector.types.append(Diagnostic(
                source.display,
                f'该属性的最后一个表达式应为 {expected}，'
                f'实际是 {result.last_statement_type}',
                block.line, 1, CATEGORY_TYPE,
            ))
    return result


def _locate(text: str, offset: int) -> tuple[int, int]:
    line = text.count('\n', 0, offset) + 1
    column = offset - text.rfind('\n', 0, offset)
    return line, column
