"""元数据完整性与命名重复检查。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from achi.errors import Diagnostic, SourceError
from achi.events import EventCatalog
from achi.build.manifest import Manifest
from achi.paths import FUNCTION_DIR, INIT_DIR
from achi.source import event_name, form_name, function_name, init_name


@dataclass(frozen=True, slots=True)
class SourceIndex:
    """本次构建的注册名 → 定义处路径。"""

    functions: Mapping[str, str]
    forms: Mapping[str, str]
    events: Mapping[str, str]


def _add(
    store: dict[str, str], name: str, path: str, line: int, kind: str,
    errors: list[Diagnostic],
) -> None:
    previous = store.get(name)
    if previous is not None:
        errors.append(Diagnostic(
            path, f"{kind}名 '{name}' 重复（已定义于 {previous}）", line))
        return
    store[name] = path


def collect_sources(
    manifest: Manifest, events_catalog: EventCatalog | None = None,
) -> tuple[SourceIndex, list[Diagnostic]]:
    errors: list[Diagnostic] = []
    functions: dict[str, str] = {}
    forms: dict[str, str] = {}
    events: dict[str, str] = {}

    for subdir in (INIT_DIR, FUNCTION_DIR):
        for source in manifest.of(subdir):
            name = (init_name(source) if subdir == INIT_DIR
                    else function_name(source))
            _add(functions, name, source.display,
                 source.header.line('name'), '函数', errors)

    for source in manifest.forms:
        if not source.header.get('type'):
            errors.append(Diagnostic(
                source.display, '块注释缺少 Type: <long|modal|popup>'))
        try:
            name = form_name(source)
        except SourceError as exc:
            errors.append(exc.diagnostic)
            continue
        _add(forms, name, source.display,
             source.header.line('name') if source.header.get('name')
             else source.header.line('type'), '表单', errors)

    for source in manifest.events:
        mc_event = source.header.get('event')
        if not mc_event:
            errors.append(Diagnostic(
                source.display, '块注释缺少 Event: <MC 事件名>'))
        elif events_catalog and events_catalog.available \
                and mc_event not in events_catalog:
            errors.append(Diagnostic(
                source.display,
                f'未知事件 {mc_event}（见 LANGUAGE/EVENTS/ 分类文档）',
                source.header.line('event'),
            ))
        _add(events, event_name(source), source.display,
             source.header.line('event'), '侦听器', errors)

    return SourceIndex(functions, forms, events), errors
