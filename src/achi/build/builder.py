"""五步构建管线：源文件 → install.mcfunction。

管线顺序固定：init 注册 → 事件 → 函数 → 表单 → init 调用。
每个源文件的处理步骤：文件头解析 → 段拆分 → 去注释 → 转义 → 压缩，
合并后再整体压缩一次。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from achi.checks import CheckOptions, run_checks
from achi.errors import SourceError
from achi.forms import compile_form, parse_kind
from .manifest import Manifest, Names, collect_names
from achi.paths import Project
from .registry import (
    Registry,
    merge_registry,
    next_build_count,
    render_uninstall,
    write_uninstall,
)
from achi.source import SourceFile, event_name, form_name, init_name, function_name
from achi.text import (
    compress,
    escape_command,
    escape_hpl_string,
    escape_multiline_strings,
    quote_command,
    strip_comments,
)

TIMESTAMP_FORMAT = '%Y-%m-%d %H:%M:%S'

# 事件回调的默认 onerror：出错时把事件名、侦听器名和 error 打到聊天栏。
# 事件回调不写错误输出就完全静默，因此由构建统一补上；表单走 OnError: 字段。
# 文本统一交给 json.fast_dumps 编码——error 是多行文本且可能含引号、反斜杠，直接拼进 JSON 会破坏解析。
EVENT_ONERROR_TEMPLATE = (
    "_ = {func, command.fast_set('@p', True)}\n"
    "msg = '§aEVENT - §bLISTENER\\n§c' + error\n"
    "cmd = 'tellraw @a {\"rawtext\":[{\"text\":' + {func, json.fast_dumps(msg)} + '}]}'\n"
    "_ = {command, cmd}\n"
    "return True"
)


def _event_onerror(mc_event: str, listener: str) -> str:
    """生成事件的默认 onerror 代码（未做命令层转义）。"""
    return (
        EVENT_ONERROR_TEMPLATE
        .replace('EVENT', escape_hpl_string(mc_event))
        .replace('LISTENER', escape_hpl_string(listener))
    )


@dataclass(frozen=True, slots=True)
class BuildInfo:
    """构建标识：编译次序与时间戳（注入后可复现输出）。"""

    count: int
    timestamp: str

    @classmethod
    def now(
        cls, count: int, clock: Callable[[], datetime] = datetime.now,
    ) -> BuildInfo:
        return cls(count, clock().strftime(TIMESTAMP_FORMAT))


@dataclass(frozen=True, slots=True)
class BuildResult:
    info: BuildInfo
    install: str
    uninstall: str
    registry: Registry


class BuildFailed(Exception):
    """静态检查未通过；构建中止，但注册清单与卸载脚本已更新。"""

    def __init__(self, diagnostics, registry: Registry):
        self.diagnostics = tuple(diagnostics)
        self.registry = registry
        super().__init__('\n'.join(str(item) for item in self.diagnostics))


def _expand_body(source: SourceFile) -> str:
    return strip_comments(source.text, source.display).strip()


def _function_instructions(
    source: SourceFile, name: str, *, escape_multiline: bool = False,
) -> list[str]:
    body = _expand_body(source)
    if not body:
        raise SourceError(source.display, f'函数 {name} 为空')
    if escape_multiline:
        body = escape_multiline_strings(body)
    return [
        f'customfunction remove {quote_command(name)}',
        f'customfunction add {quote_command(name)} '
        f'"{compress(escape_command(body))}"',
    ]


def process_init(manifest: Manifest, info: BuildInfo) -> list[str]:
    counts = (
        len(manifest.init), len(manifest.events),
        len(manifest.functions), len(manifest.forms),
    )
    message = (
        '§e--------------------\\n'
        '§f正在安装 §aAchi §f脚本文件……\\n'
        f'§7编译次序: §f{info.count}  §7编译时刻: §f{info.timestamp}\\n'
        f'§7初始化: §f{counts[0]}  §7事件: §f{counts[1]}'
        f'  §7函数: §f{counts[2]}  §7表单: §f{counts[3]}'
    )
    parts = [
        f'# Achi - 编译 #{info.count} @ {info.timestamp}',
        f'tellraw @a {{"rawtext":[{{"text":"{message}"}}]}}',
    ]
    for source in manifest.init:
        parts.extend(_function_instructions(source, init_name(source)))
    return parts


def process_events(manifest: Manifest) -> list[str]:
    parts: list[str] = []
    for source in manifest.events:
        mc_event = source.header.get('event')
        if not mc_event:
            raise SourceError(
                source.display, '块注释缺少 Event: <MC 事件名>')
        name = event_name(source)
        body = _expand_body(source)
        if not body:
            raise SourceError(source.display, '事件处理代码为空')
        parts.append(f'systemevent destroy {quote_command(name)}')
        parts.append(
            f'systemevent listen {quote_command(mc_event)} '
            f'{quote_command(name)} '
            f'"{compress(escape_command(body))}" '
            f'"{compress(escape_command(_event_onerror(mc_event, name)))}"')
    return parts


def process_functions(manifest: Manifest) -> list[str]:
    parts: list[str] = []
    for source in manifest.functions:
        # 按约定只在 03_functions/ 启用跨行字符串字面量的换行转义。
        parts.extend(_function_instructions(
            source, function_name(source), escape_multiline=True))
    return parts


def process_forms(manifest: Manifest) -> list[str]:
    parts: list[str] = []
    for source in manifest.forms:
        kind_value = source.header.get('type')
        if not kind_value:
            raise SourceError(
                source.display, '块注释缺少 Type: <long|modal|popup>')
        kind = parse_kind(kind_value, source.display)
        name = form_name(source)
        document = _expand_body(source)
        lines = compile_form(name, kind, document, source.display)
        parts.append(compress('\n'.join(lines)))
    return parts


def process_init_call(manifest: Manifest) -> list[str]:
    return [
        f'customfunction call @p ~ ~ ~ {quote_command(init_name(source))}'
        for source in manifest.init
    ]


def compile_install(manifest: Manifest, info: BuildInfo) -> str:
    """生成 install.mcfunction 的完整文本（不含 BOM 与换行转换）。"""
    sections = [
        '\n'.join(process_init(manifest, info)),
        '\n'.join(process_events(manifest)),
        '\n'.join(process_functions(manifest)),
        '\n'.join(process_forms(manifest)),
        '\n'.join(process_init_call(manifest)),
    ]
    return compress('\n'.join(sections))


def write_install(project: Project, text: str) -> None:
    # 与旧版一致：utf-8-sig（BOM）+ 平台默认换行
    with project.install_path.open('w', encoding='utf-8-sig') as handle:
        handle.write(text)


def build(
    project: Project | None = None,
    *,
    info: BuildInfo | None = None,
    options: CheckOptions | None = None,
    clock: Callable[[], datetime] = datetime.now,
) -> BuildResult:
    """完整构建，返回产物文本；检查失败抛 :class:`BuildFailed`。"""
    project = project or Project.default()
    options = options or CheckOptions()
    if info is None:
        info = BuildInfo.now(next_build_count(project), clock)

    manifest = Manifest.load(project)
    names: Names = collect_names(manifest)
    registry = merge_registry(
        project, names.events, names.functions, names.forms)

    uninstall = render_uninstall(registry, info.count, info.timestamp)
    write_uninstall(project, uninstall)

    diagnostics = run_checks(manifest, options)
    if diagnostics:
        raise BuildFailed(diagnostics, registry)

    install = compile_install(manifest, info)
    write_install(project, install)
    return BuildResult(info, install, uninstall, registry)
