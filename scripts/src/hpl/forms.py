"""表单缩进文档：解析、校验与指令生成。

源文件里的表单是缩进文档：

    Title:
      return '标题'
    Button:
      Text:
        return '按钮'
      OnSelect:
        _ = {func, function.call('some/action')}

本模块把它编译为 ``customform add`` / ``edit*form`` / ``customform onsubmit``
等指令行（未压缩）。解析、校验、生成三步分开，检查器可以只调用前两步。

``{ref, <type>, <索引>}`` 的索引语义随表单类型不同，见 ``validate_refs``。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum

from .errors import SourceError
from .text import (
    column_at,
    escape_command,
    has_return_statement,
    line_at,
    mask_strings,
)

# ---------------------------------------------------------------------------
# schema
# ---------------------------------------------------------------------------


class FormKind(StrEnum):
    LONG = 'long'
    MODAL = 'modal'
    POPUP = 'popup'

    @property
    def edit_prefix(self) -> str:
        return _EDIT_PREFIX[self]

    @property
    def allowed_elements(self) -> frozenset[str]:
        return _ALLOWED_ELEMENTS[self]


@dataclass(frozen=True, slots=True)
class ElementSpec:
    """一种表单元素的编辑指令与可写属性。"""

    name: str
    edit_command: str | None = None
    props: tuple[str, ...] = ()
    repeatable_props: tuple[str, ...] = ()
    value_type: str | None = None
    appendable: bool = True


ELEMENTS: dict[str, ElementSpec] = {
    'button': ElementSpec('button', 'editbutton', ('text', 'icon', 'onselect')),
    'label': ElementSpec('label', 'editlabel', ('label',)),
    'header': ElementSpec('header', 'editlabel', ('header',)),
    'divider': ElementSpec('divider'),
    'input': ElementSpec(
        'input', 'editinput',
        ('text', 'default', 'placeholder', 'tooltip'), value_type='str'),
    'toggle': ElementSpec(
        'toggle', 'edittoggle',
        ('text', 'default', 'tooltip'), value_type='bool'),
    'dropdown': ElementSpec(
        'dropdown', 'editdropdown',
        ('text', 'default', 'tooltip', 'option'),
        repeatable_props=('option',), value_type='int'),
    'slider': ElementSpec(
        'slider', 'editslider',
        ('text', 'default', 'min', 'max', 'step', 'tooltip'),
        value_type='float'),
    'stepslider': ElementSpec(
        'stepslider', 'editstepslider',
        ('text', 'default', 'tooltip', 'step'),
        repeatable_props=('step',), value_type='int'),
    'button1': ElementSpec(
        'button1', props=('text', 'onselect'), appendable=False),
    'button2': ElementSpec(
        'button2', props=('text', 'onselect'), appendable=False),
}

_EDIT_PREFIX = {
    FormKind.LONG: 'editlongform',
    FormKind.MODAL: 'editmodalform',
    FormKind.POPUP: 'editpopupform',
}

_ALLOWED_ELEMENTS = {
    FormKind.LONG: frozenset({'button', 'label', 'header', 'divider'}),
    FormKind.MODAL: frozenset({
        'input', 'toggle', 'dropdown', 'slider', 'stepslider',
        'label', 'header', 'divider',
    }),
    FormKind.POPUP: frozenset({'button1', 'button2'}),
}

# 元素段里允许写入 ``OnSubmit:`` 的元素（即带用户取值的元素）
VALUE_ELEMENTS = frozenset(
    name for name, spec in ELEMENTS.items() if spec.value_type)

TOP_KEYS = frozenset({'title', 'content', 'onsubmit', 'oncancel', 'onerror'})

# 键的规范拼写：源文件里一律首字母大写（多词用驼峰，与 OnSubmit: 一致）
KEY_CANON = {
    'title': 'Title', 'content': 'Content',
    'button1': 'Button1', 'button2': 'Button2',
    'onsubmit': 'OnSubmit', 'oncancel': 'OnCancel', 'onerror': 'OnError',
    'button': 'Button', 'label': 'Label', 'header': 'Header', 'divider': 'Divider',
    'input': 'Input', 'toggle': 'Toggle', 'dropdown': 'Dropdown',
    'slider': 'Slider', 'stepslider': 'StepSlider',
    'text': 'Text', 'default': 'Default', 'placeholder': 'Placeholder',
    'tooltip': 'Tooltip', 'icon': 'Icon', 'onselect': 'OnSelect',
    'option': 'Option', 'min': 'Min', 'max': 'Max', 'step': 'Step',
}

_KEY_LINE_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*$')
_ANY_REF_RE = re.compile(r'\{ref\b[^}]*\}')
_FIXED_REF_RE = re.compile(
    r'\{ref\s*,\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*(-?\d+)\s*\}')


# ---------------------------------------------------------------------------
# 文档模型
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class CodeBlock:
    """一段缩进代码；``line`` 用于把诊断指回源文件。"""

    line: int = 1
    lines: list[str] = field(default_factory=list)

    def append(self, text: str, lineno: int) -> None:
        if not self.lines:
            self.line = lineno
        self.lines.append(text)


@dataclass(slots=True)
class FormElement:
    type: str
    line: int = 1
    props: dict[str, list[CodeBlock]] = field(default_factory=dict)


@dataclass(slots=True)
class FormDocument:
    top: dict[str, CodeBlock] = field(default_factory=dict)
    elements: list[FormElement] = field(default_factory=list)

    @property
    def buttons(self) -> list[FormElement]:
        return [element for element in self.elements if element.type == 'button']


def parse_kind(value: str, path: str) -> FormKind:
    try:
        return FormKind(value)
    except ValueError:
        raise SourceError(path, f'未知表单类型 {value}') from None


def _check_key_case(key: str, low: str, path: str, lineno: int) -> None:
    canonical = KEY_CANON.get(low)
    if canonical and key != canonical:
        raise SourceError(
            path, f'键要统一首字母大写：{key}: → {canonical}:', line=lineno)


def parse_form_doc(text: str, path: str) -> FormDocument:
    """解析缩进文档，保留源码顺序（元素顺序即索引）。"""
    document = FormDocument()
    current_top: str | None = None
    current_element: FormElement | None = None
    current_prop: CodeBlock | None = None

    for lineno, raw_line in enumerate(text.split('\n'), 1):
        if not raw_line.strip():
            continue
        stripped = raw_line.strip()
        indent = len(raw_line) - len(raw_line.lstrip(' '))
        match = _KEY_LINE_RE.match(stripped)

        if match:
            key = match.group(1)
            low = key.lower()

            if indent == 0:
                _check_key_case(key, low, path, lineno)
                current_prop = None
                if low in ELEMENTS:
                    current_element = FormElement(low, lineno)
                    document.elements.append(current_element)
                    current_top = None
                elif low in TOP_KEYS:
                    if low in document.top:
                        raise SourceError(
                            path, f'顶层键 {key}: 重复出现', line=lineno)
                    document.top[low] = CodeBlock(line=lineno)
                    current_element = None
                    current_top = low
                else:
                    raise SourceError(
                        path, f'未知顶层键 {key}:', line=lineno)
                continue

            if indent == 2 and current_element is not None:
                _check_key_case(key, low, path, lineno)
                spec = ELEMENTS[current_element.type]
                if low in current_element.props and low not in spec.repeatable_props:
                    raise SourceError(
                        path,
                        f'子键 {KEY_CANON.get(low, key)}: 重复出现',
                        line=lineno,
                    )
                block = CodeBlock(line=lineno)
                current_element.props.setdefault(low, []).append(block)
                current_prop = block
                continue

        if current_prop is not None:
            current_prop.append(stripped, lineno)
        elif current_top is not None:
            document.top[current_top].append(stripped, lineno)
        elif current_element is not None:
            raise SourceError(path, '元素段内缺少子键', line=lineno)
        else:
            raise SourceError(path, '代码行前缺少键', line=lineno)

    return document


def code_block(block: CodeBlock, path: str) -> str:
    """把缩进收集到的代码行拼成代码块（去空行、去行首缩进）。"""
    code = '\n'.join(line.strip() for line in block.lines if line.strip())
    if not code:
        raise SourceError(path, '代码块为空', line=block.line)
    return code


# ---------------------------------------------------------------------------
# 校验：元素 / 属性 / ref
# ---------------------------------------------------------------------------


def _validate_elements(kind: FormKind, document: FormDocument, path: str) -> None:
    allowed = kind.allowed_elements
    for element in document.elements:
        if element.type not in allowed:
            raise SourceError(
                path, f'{kind.value} 表单不支持 {element.type} 元素',
                element.line)
        for prop in element.props:
            if prop == 'onsubmit':
                if element.type not in VALUE_ELEMENTS:
                    raise SourceError(
                        path, f'{element.type} 元素没有取值，不能写 OnSubmit:',
                        element.line)
                continue
            if prop not in ELEMENTS[element.type].props:
                raise SourceError(
                    path, f'{element.type} 元素不支持属性 {prop}:',
                    element.line)
    if kind is FormKind.MODAL and 'content' in document.top:
        raise SourceError(
            path, 'modal 表单没有 content', document.top['content'].line)


class RefScope(StrEnum):
    SUBMIT = 'submit'
    CANCEL = 'cancel'
    ERROR = 'error'


def _expected_ref_type(
    kind: FormKind, document: FormDocument, scope: RefScope,
    index: int, path: str, line: int, column: int,
) -> str | None:
    """返回该 ref 应有的类型；``None`` 表示不做类型约束。"""
    if index < -1:
        raise SourceError(
            path, f'{{ref, <type>, {index}}} 索引越界（不能小于 -1）',
            line, column)
    if scope is RefScope.CANCEL:
        if index == -1:
            return 'int'
        if index in (0, 1, 2):
            return 'bool'
        raise SourceError(
            path, f'{{ref, <type>, {index}}} 索引越界'
                  '（取消回调只有 0/1/2，或用 -1 取原始值）',
            line, column)

    if kind is FormKind.POPUP:
        if index == -1:
            return 'bool'
        if index in (0, 1):
            return 'bool'
        raise SourceError(
            path, f'{{ref, <type>, {index}}} 索引越界'
                  '（信息表单只有按钮 0 和 1，或用 -1 取原始值）',
            line, column)

    if kind is FormKind.LONG:
        if index == -1:
            return 'int'
        buttons = document.buttons
        if index >= len(buttons):
            raise SourceError(
                path,
                f'{{ref, <type>, {index}}} 索引越界（本表单共 {len(buttons)} 个按钮）',
                line, column,
            )
        return 'bool'

    # modal：索引是元素索引（含 label / header / divider）
    if index == -1:
        return None
    if index >= len(document.elements):
        raise SourceError(
            path,
            f'{{ref, <type>, {index}}} 索引越界'
            f'（本表单共 {len(document.elements)} 个元素）',
            line, column,
        )
    element = document.elements[index]
    value_type = ELEMENTS[element.type].value_type
    if value_type is None:
        raise SourceError(
            path, f'元素 {index} 是 {element.type}，没有取值', line, column)
    return value_type


def validate_refs(
    code: str, kind: FormKind, document: FormDocument,
    path: str, scope: RefScope = RefScope.SUBMIT, base_line: int = 1,
) -> None:
    """校验回调里的 ``{ref, <type>, <索引>}``（字符串内部不扫描）。

    只认完整写法；``-1`` 是原始值写法。索引含义由 ``kind`` 与 ``scope`` 决定。
    ``base_line`` 是代码块首行在源文件中的行号。
    """
    masked = mask_strings(code)
    for match in _ANY_REF_RE.finditer(masked):
        offset = match.start()
        line = line_at(code, offset) + base_line - 1
        column = column_at(code, offset)
        token = code[offset:match.end()]
        fixed = _FIXED_REF_RE.fullmatch(token)
        if not fixed:
            raise SourceError(
                path,
                'ref 要写成完整写法 {ref, <type>, <索引>}，'
                f'当前是 {token}',
                line, column,
            )
        type_name = fixed.group(1)
        index = int(fixed.group(2))
        expected = _expected_ref_type(
            kind, document, scope, index, path, line, column)
        if expected is not None and type_name != expected:
            raise SourceError(
                path,
                f'{{ref, {type_name}, {index}}} 的值类型应为 {expected}',
                line, column,
            )


# ---------------------------------------------------------------------------
# 指令生成
# ---------------------------------------------------------------------------


def _append_dispatch_chain(
    chain: list[str], keyword: str, index: int, code: str,
) -> None:
    chain.append(f'{keyword} {{ref, bool, {index}}}:')
    chain.extend(code.split('\n'))


def _build_dispatch_chain(
    kind: FormKind, document: FormDocument, path: str,
) -> list[str]:
    chain: list[str] = []

    def on_select(element: FormElement, index: int) -> None:
        blocks = element.props.get('onselect')
        if not blocks:
            return
        for block in blocks:
            code = code_block(block, path)
            if has_return_statement(code):
                raise SourceError(
                    path,
                    'OnSelect: 不能使用 return；'
                    '它位于自动生成的按钮分发链中，会跳过全局 OnSubmit',
                    block.line,
                )
        code = '\n'.join(code_block(block, path) for block in blocks)
        _append_dispatch_chain(chain, 'if' if not chain else 'elif', index, code)

    if kind is FormKind.POPUP:
        by_type = {element.type: element for element in document.elements}
        for name, index in (('button1', 1), ('button2', 0)):
            if name in by_type:
                on_select(by_type[name], index)
    else:
        for ordinal, element in enumerate(
                (el for el in document.elements if el.type == 'button')):
            on_select(element, ordinal)

    if chain:
        chain.append('fi')
    return chain


def compile_form(
    name: str, kind: str | FormKind, doc_text: str, path: str,
) -> tuple[str, ...]:
    """把表单文档编译为注册指令行（未压缩）。"""
    if not isinstance(kind, FormKind):
        kind = parse_kind(kind, path)
    document = parse_form_doc(doc_text, path)
    _validate_elements(kind, document, path)

    prefix = kind.edit_prefix
    quoted = f'"{name}"'
    lines = [f'customform remove {quoted}', f'customform add {quoted} {kind.value}']

    if 'title' in document.top:
        body = escape_command(code_block(document.top['title'], path))
        lines.append(f'{prefix} {quoted} title "{body}"')
    else:
        lines.append(f"{prefix} {quoted} title \"return '{name}'\"")

    if 'content' in document.top:
        body = escape_command(code_block(document.top['content'], path))
        lines.append(f'{prefix} {quoted} content "{body}"')

    if kind is FormKind.POPUP:
        seen: set[str] = set()
        for element in document.elements:
            if element.type in seen:
                raise SourceError(
                    path, f'{KEY_CANON[element.type]}: 重复出现', element.line)
            seen.add(element.type)
            blocks = element.props.get('text')
            if not blocks:
                raise SourceError(
                    path, f'{KEY_CANON[element.type]}: 缺少 Text: 子键',
                    element.line)
            body = escape_command(code_block(blocks[0], path))
            lines.append(f'editpopupform {quoted} {element.type} "{body}"')
    else:
        lines.extend(
            f'{prefix} {quoted} append {element.type}'
            for element in document.elements if ELEMENTS[element.type].appendable
        )

    for index, element in enumerate(document.elements):
        command = ELEMENTS[element.type].edit_command
        if command is None:
            continue
        repeatable = ELEMENTS[element.type].repeatable_props
        for prop, blocks in element.props.items():
            if prop in ('onselect', 'onsubmit'):
                continue
            for block in blocks:
                body = escape_command(code_block(block, path))
                action = 'append' if prop in repeatable else prop
                lines.append(f'{command} {quoted} {index} {action} "{body}"')

    body_parts: list[str] = []

    for element in document.elements:
        for block in element.props.get('onsubmit', []):
            code = code_block(block, path)
            if has_return_statement(code):
                raise SourceError(
                    path,
                    'OnSubmit: 元素级 OnSubmit 不能使用 return；'
                    '它会被拼接在全局 OnSubmit 之前，return 会跳过后续提交代码',
                    block.line,
                )
            validate_refs(code, kind, document, path, base_line=block.line)
            body_parts.append(code)

    dispatch = _build_dispatch_chain(kind, document, path)
    if dispatch:
        body_parts.append('\n'.join(dispatch))

    if 'onsubmit' in document.top:
        block = document.top['onsubmit']
        submit = code_block(block, path)
        validate_refs(submit, kind, document, path, base_line=block.line)
        body_parts.append(submit)

    if body_parts:
        body = escape_command('\n'.join(body_parts))
        if 'onerror' in document.top:
            block = document.top['onerror']
            error = code_block(block, path)
            validate_refs(
                error, kind, document, path, RefScope.ERROR, block.line)
            error_body = escape_command(error)
            lines.append(f'customform onsubmit {quoted} "{body}" "{error_body}"')
        else:
            lines.append(f'customform onsubmit {quoted} "{body}"')

    if 'oncancel' in document.top:
        block = document.top['oncancel']
        cancel = code_block(block, path)
        validate_refs(
            cancel, kind, document, path, RefScope.CANCEL, block.line)
        lines.append(
            f'customform oncancel {quoted} "{escape_command(cancel)}"')

    lines.append(f'customform save {quoted}')
    return tuple(lines)


def validate_document(
    name: str, kind: FormKind, doc_text: str, path: str,
) -> None:
    """只校验、不生成指令（检查器使用）。"""
    compile_form(name, kind, doc_text, path)
