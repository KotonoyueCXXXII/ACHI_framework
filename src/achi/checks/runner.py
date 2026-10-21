"""静态检查编排：分组执行、去重、汇总。"""

from __future__ import annotations

from dataclasses import dataclass

from achi.api import ApiCatalog, default_catalog
from achi.errors import Diagnostic
from achi.events import EventCatalog, default_event_catalog
from achi.build.manifest import Manifest
from achi.paths import Project
from .form_docs import check_form_docs
from .language import analyze_language
from .metadata import SourceIndex, collect_sources
from .options import CheckOptions
from .references import check_form_refs, check_function_calls


@dataclass(frozen=True, slots=True)
class CheckGroup:
    title: str
    diagnostics: tuple[Diagnostic, ...]

    @property
    def ok(self) -> bool:
        return not self.diagnostics


@dataclass(frozen=True, slots=True)
class CheckReport:
    groups: tuple[CheckGroup, ...]
    index: SourceIndex

    def diagnostics(self) -> list[Diagnostic]:
        """按出现顺序去重后的全部诊断。"""
        seen: set[str] = set()
        unique: list[Diagnostic] = []
        for group in self.groups:
            for diagnostic in group.diagnostics:
                rendered = diagnostic.render()
                if rendered in seen:
                    continue
                seen.add(rendered)
                unique.append(diagnostic)
        return unique


def check_project(
    project: Project,
    options: CheckOptions,
    *,
    api_catalog: ApiCatalog | None = None,
    event_catalog: EventCatalog | None = None,
) -> CheckReport:
    """只读检查：解析失败的文件跳过，错误一并返回。"""
    manifest, parse_errors = Manifest.load_tolerant(project)
    return build_report(
        manifest, options, parse_errors,
        api_catalog=api_catalog, event_catalog=event_catalog,
    )


def build_report(
    manifest: Manifest,
    options: CheckOptions,
    parse_errors: list[Diagnostic] | None = None,
    *,
    api_catalog: ApiCatalog | None = None,
    event_catalog: EventCatalog | None = None,
) -> CheckReport:
    events = event_catalog or default_event_catalog(str(manifest.project.root))
    index, metadata_errors = collect_sources(manifest, events)
    errors = list(parse_errors or []) + list(metadata_errors)

    groups = [
        CheckGroup('检查元数据与命名', tuple(errors)),
        CheckGroup('检查表单文档', tuple(check_form_docs(manifest))),
    ]
    if options.func_refs:
        groups.append(CheckGroup(
            '检查函数调用目标',
            tuple(check_function_calls(manifest.project, set(index.functions))),
        ))
    if options.form_refs:
        groups.append(CheckGroup(
            '检查表单引用',
            tuple(check_form_refs(manifest.project, set(index.forms))),
        ))

    if options.syntax or options.api or options.types:
        catalog = api_catalog or default_catalog(str(manifest.project.root))
        language = analyze_language(manifest, catalog)
        if options.syntax:
            groups.append(CheckGroup('检查 HPL 语法', language.syntax))
        if options.api:
            groups.append(CheckGroup('检查 API 调用', language.api))
        if options.types:
            groups.append(CheckGroup('检查类型', language.types))
    return CheckReport(tuple(groups), index)


def run_checks(
    manifest: Manifest,
    options: CheckOptions | None = None,
    *,
    api_catalog: ApiCatalog | None = None,
    event_catalog: EventCatalog | None = None,
) -> list[Diagnostic]:
    """构建入口使用的扁平诊断列表。"""
    return build_report(
        manifest, options or CheckOptions(),
        api_catalog=api_catalog, event_catalog=event_catalog,
    ).diagnostics()
