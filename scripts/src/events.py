"""服务端事件目录：从 ``EVENTS/`` 与 ``LANGUAGE/05_events.md`` 收集事件名。

``EVENTS/`` 是官方全量索引；``05_events.md`` 补充官方未收录的隐藏接口
（如 ``OnSimTickServerEvent``）。两者取并集，未知事件在构建期即可发现。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_INDEX_ROW_RE = re.compile(r'^\|\s*\[([A-Za-z_][A-Za-z0-9_]*)\]')
_TRAP_HEADING_RE = re.compile(r'^#{2,4}\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:—.*)?$')
_CATEGORY_HEADING_RE = re.compile(r'^##\s+([A-Za-z_][A-Za-z0-9_]*)\s*$')


@dataclass(frozen=True, slots=True)
class EventCatalog:
    names: frozenset[str]

    @property
    def available(self) -> bool:
        return bool(self.names)

    def __contains__(self, name: str) -> bool:
        return name in self.names


def load_event_names(project_root: Path) -> EventCatalog:
    names: set[str] = set()

    events_dir = project_root / 'EVENTS'
    for path in sorted(events_dir.glob('*.md')):
        with path.open('r', encoding='utf-8') as handle:
            for line in handle:
                match = _INDEX_ROW_RE.match(line)
                if match:
                    names.add(match.group(1))
        # 分类文档里的事件正文标题（兜底，索引未列全时仍可识别）
        with path.open('r', encoding='utf-8') as handle:
            for line in handle:
                match = _CATEGORY_HEADING_RE.match(line.rstrip('\n'))
                if match:
                    names.add(match.group(1))

    trap_path = project_root / 'LANGUAGE' / '05_events.md'
    if trap_path.exists():
        with trap_path.open('r', encoding='utf-8') as handle:
            for line in handle:
                match = _TRAP_HEADING_RE.match(line.rstrip('\n'))
                if match:
                    names.add(match.group(1))

    return EventCatalog(frozenset(names))


@lru_cache(maxsize=4)
def default_event_catalog(project_root: str) -> EventCatalog:
    return load_event_names(Path(project_root))
