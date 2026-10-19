"""诊断信息与源码错误。

统一使用 VS Code problem matcher 可解析的格式：

    <路径>(<行>,<列>): error: <消息>

``SourceError`` 用于"无法继续"的解析失败；``Diagnostic`` 用于可以继续
收集的检查结果。两者共享同一渲染格式，构建与检查入口无需分别处理。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Diagnostic:
    """一条带位置的诊断信息。

    ``category`` 只用于检查分组（syntax / api / type），不参与渲染。
    """

    path: str
    message: str
    line: int = 1
    column: int = 1
    category: str = 'general'

    def render(self) -> str:
        return f'{self.path}({self.line},{self.column}): error: {self.message}'

    def __str__(self) -> str:
        return self.render()


class SourceError(Exception):
    """源码解析错误；异常消息即 problem matcher 格式。"""

    def __init__(self, path: str, message: str, line: int = 1, column: int = 1):
        self.diagnostic = Diagnostic(path, message, line, column)
        super().__init__(self.diagnostic.render())
