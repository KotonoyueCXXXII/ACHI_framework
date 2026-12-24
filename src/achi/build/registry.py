"""构建注册清单与卸载脚本。

``registry.json`` 记录历史上出现过的全部注册名（并集），
``uninstall.mcfunction`` 按清单逐项销毁。清单丢失时从旧卸载脚本反推。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from achi.paths import Project
from achi.text import quote_command, unescape_command

_REGISTRY_KEYS = ('events', 'functions', 'forms')


@dataclass
class Registry:
    events: list[str] = field(default_factory=list)
    functions: list[str] = field(default_factory=list)
    forms: list[str] = field(default_factory=list)

    def merge(
        self, events: Iterable[str], functions: Iterable[str], forms: Iterable[str],
    ) -> Registry:
        self.events = sorted(set(self.events) | set(events))
        self.functions = sorted(set(self.functions) | set(functions))
        self.forms = sorted(set(self.forms) | set(forms))
        return self

    def to_dict(self) -> dict[str, list[str]]:
        return {key: list(getattr(self, key)) for key in _REGISTRY_KEYS}

    def counts(self) -> tuple[int, int, int]:
        return len(self.events), len(self.functions), len(self.forms)

    @classmethod
    def from_dict(cls, data: dict) -> Registry:
        return cls(**{
            key: list(data.get(key, []))
            for key in _REGISTRY_KEYS
        })


def next_build_count(project: Project) -> int:
    """读取 ``build_count`` 并递增，返回本次编译次序。"""
    project.data_dir.mkdir(parents=True, exist_ok=True)
    counter_file = project.counter_path
    try:
        count = int(counter_file.read_text(encoding='utf-8').strip())
    except (FileNotFoundError, ValueError):
        count = 0
    count += 1
    counter_file.write_text(str(count), encoding='utf-8')
    return count


def seed_from_uninstall(path: Path) -> Registry:
    """从旧卸载脚本解析历史注册名（清单丢失时的恢复种子）。"""
    def read_name(argument: str) -> str:
        argument = argument.strip()
        if (len(argument) >= 2 and argument[0] == '"'
                and argument[-1] == '"'):
            return unescape_command(argument[1:-1])
        return argument

    registry = Registry()
    if not path.exists():
        return registry
    with path.open('r', encoding='utf-8-sig') as handle:
        for line in handle:
            line = line.strip()
            if line.startswith('systemevent destroy '):
                registry.events.append(read_name(
                    line.removeprefix('systemevent destroy ')))
            elif line.startswith('customfunction remove '):
                registry.functions.append(read_name(
                    line.removeprefix('customfunction remove ')))
            elif line.startswith('customform remove '):
                registry.forms.append(read_name(
                    line.removeprefix('customform remove ')))
    return registry


def load_registry(project: Project) -> Registry:
    """读取清单；文件缺失或损坏时退回到卸载脚本的种子。"""
    try:
        data = json.loads(project.registry_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return seed_from_uninstall(project.uninstall_path)
    if not isinstance(data, dict):
        return seed_from_uninstall(project.uninstall_path)
    return Registry.from_dict(data)


def write_registry(project: Project, registry: Registry) -> None:
    project.data_dir.mkdir(parents=True, exist_ok=True)
    project.registry_path.write_text(
        json.dumps(registry.to_dict(), ensure_ascii=False, indent=2),
        encoding='utf-8',
    )


def merge_registry(
    project: Project, events: Iterable[str], functions: Iterable[str],
    forms: Iterable[str],
) -> Registry:
    """把本次构建的名字并入持久化清单（历史并集），并写回。"""
    registry = load_registry(project).merge(events, functions, forms)
    write_registry(project, registry)
    return registry


def render_uninstall(registry: Registry, count: int, timestamp: str) -> str:
    lines = [
        '# Achi - 卸载脚本',
        f'# 生成自 achi build 编译 #{count} @ {timestamp}',
        '',
        'tellraw @a {"rawtext":[{"text":"§e--------------------\\n§c正在卸载 §6Achi §c脚本文件……\\n§e--------------------"}]}',
        '',
        '# ── 销毁所有系统事件 ──',
    ]
    lines.extend(
        f'systemevent destroy {quote_command(name)}'
        for name in registry.events)
    lines.extend(['', '# ── 移除所有自定义函数 ──'])
    lines.extend(
        f'customfunction remove {quote_command(name)}'
        for name in registry.functions)
    lines.extend(['', '# ── 移除所有表单 ──'])
    lines.extend(
        f'customform remove {quote_command(name)}'
        for name in registry.forms)
    lines.extend([
        '',
        'tellraw @a {"rawtext":[{"text":"§a--------------------\\n§aAchi 脚本文件已卸载完成。\\n§e--------------------"}]}',
        '',
    ])
    return '\n'.join(lines)


def write_uninstall(project: Project, text: str) -> None:
    with project.uninstall_path.open(
            'w', encoding='utf-8-sig', newline='\n') as handle:
        handle.write(text)
