"""构建清单：一次读入全部源文件，供构建与检查共用。"""

from __future__ import annotations

from dataclasses import dataclass

from achi.errors import Diagnostic, SourceError
from achi.paths import EVENT_DIR, FORM_DIR, FUNCTION_DIR, INIT_DIR, Project
from achi.source import (
    SourceFile,
    event_name,
    form_name,
    function_name,
    init_name,
    load_source,
)


@dataclass(frozen=True, slots=True)
class Manifest:
    project: Project
    init: tuple[SourceFile, ...]
    events: tuple[SourceFile, ...]
    functions: tuple[SourceFile, ...]
    forms: tuple[SourceFile, ...]

    @classmethod
    def load(cls, project: Project) -> Manifest:
        """严格读取：任一文件解析失败即抛 :class:`SourceError`。"""
        return cls._load(project, errors=None)

    @classmethod
    def load_tolerant(cls, project: Project) -> tuple[Manifest, list[Diagnostic]]:
        """宽松读取：解析失败的文件跳过，错误随清单一起返回。"""
        errors: list[Diagnostic] = []
        manifest = cls._load(project, errors=errors)
        return manifest, errors

    @classmethod
    def _load(
        cls, project: Project, errors: list[Diagnostic] | None,
    ) -> Manifest:
        def load_all(subdir: str) -> tuple[SourceFile, ...]:
            sources: list[SourceFile] = []
            for ref in project.iter_sources(subdir):
                try:
                    sources.append(load_source(ref))
                except SourceError as exc:
                    if errors is None:
                        raise
                    errors.append(exc.diagnostic)
            return tuple(sources)

        return cls(
            project=project,
            init=load_all(INIT_DIR),
            events=load_all(EVENT_DIR),
            functions=load_all(FUNCTION_DIR),
            forms=load_all(FORM_DIR),
        )

    @property
    def sources(self) -> tuple[SourceFile, ...]:
        return self.init + self.events + self.functions + self.forms

    def of(self, subdir: str) -> tuple[SourceFile, ...]:
        return {
            INIT_DIR: self.init,
            EVENT_DIR: self.events,
            FUNCTION_DIR: self.functions,
            FORM_DIR: self.forms,
        }[subdir]


@dataclass(frozen=True, slots=True)
class Names:
    events: tuple[str, ...]
    functions: tuple[str, ...]
    forms: tuple[str, ...]


def collect_names(manifest: Manifest) -> Names:
    """收集本次构建出现的所有事件 / 函数 / 表单注册名。"""
    return Names(
        events=tuple(event_name(source) for source in manifest.events),
        functions=tuple(
            [init_name(source) for source in manifest.init]
            + [function_name(source) for source in manifest.functions]
        ),
        forms=tuple(form_name(source) for source in manifest.forms),
    )
