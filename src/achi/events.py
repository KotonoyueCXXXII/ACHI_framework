"""服务端事件目录：从 ``LANGUAGE/EVENTS/`` 收集事件名。

``LANGUAGE/EVENTS/`` 保存官方分类文档，HPL 注解内嵌在对应事件条目中
（隐藏接口如 ``OnSimTickServerEvent`` 写在 ``世界.md``）。未知事件在构建期即可发现。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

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

    events_dir = project_root / 'LANGUAGE' / 'EVENTS'
    for path in sorted(events_dir.glob('*.md')):
        with path.open('r', encoding='utf-8') as handle:
            for line in handle:
                match = _CATEGORY_HEADING_RE.match(line.rstrip('\n'))
                if match:
                    names.add(match.group(1))

    return EventCatalog(frozenset(names))


@lru_cache(maxsize=4)
def default_event_catalog(project_root: str) -> EventCatalog:
    return load_event_names(Path(project_root))
