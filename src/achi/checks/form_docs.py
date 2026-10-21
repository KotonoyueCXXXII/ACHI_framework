"""表单缩进文档检查：顶层键、元素属性、回调里的 ref。"""

from __future__ import annotations

from achi.errors import Diagnostic, SourceError
from achi.forms import compile_form, parse_kind
from achi.build.manifest import Manifest
from achi.source import form_name
from achi.text import strip_comments


def check_form_docs(manifest: Manifest) -> list[Diagnostic]:
    errors: list[Diagnostic] = []
    for source in manifest.forms:
        kind_value = source.header.get('type')
        if not kind_value:
            continue  # 缺 Type: 由元数据检查报告
        try:
            kind = parse_kind(kind_value, source.display)
            document = strip_comments(source.text, source.display).strip()
            compile_form(form_name(source), kind, document, source.display)
        except SourceError as exc:
            errors.append(exc.diagnostic)
    return errors
