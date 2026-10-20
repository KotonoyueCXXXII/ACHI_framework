"""HPL 抽象语法树。

节点只保存源码偏移量（``offset``），行列号由诊断层按原文换算，
这样解析器不必维护行列计数，也不会因为字符串跨行而错位。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Expr:
    offset: int


@dataclass(frozen=True, slots=True)
class Literal(Expr):
    kind: str
    value: object


@dataclass(frozen=True, slots=True)
class Identifier(Expr):
    name: str


@dataclass(frozen=True, slots=True)
class Conversion(Expr):
    """``int(expr)`` / ``str(expr)`` / ``float(expr)`` / ``bool(expr)``。"""

    name: str
    argument: Expr


@dataclass(frozen=True, slots=True)
class Call(Expr):
    """``{func, module.name(args...)}``；``module`` 为 ``None`` 表示裸名调用。"""

    module: str | None
    function: str
    args: tuple[Expr, ...]

    @property
    def qualified_name(self) -> str:
        return f'{self.module}.{self.function}' if self.module else self.function


@dataclass(frozen=True, slots=True)
class Builtin(Expr):
    """``{command, ...}`` / ``{selector, ...}`` / ``{score, ...}``。"""

    kind: str
    args: tuple[Expr, ...]


@dataclass(frozen=True, slots=True)
class Ref(Expr):
    """``{ref, <type>, <index>}``。"""

    value_type: str
    index: Expr


@dataclass(frozen=True, slots=True)
class Unary(Expr):
    operator: str
    operand: Expr


@dataclass(frozen=True, slots=True)
class Binary(Expr):
    operator: str
    left: Expr
    right: Expr


@dataclass(frozen=True, slots=True)
class Stmt:
    offset: int


@dataclass(frozen=True, slots=True)
class Assign(Stmt):
    target: str
    value: Expr


@dataclass(frozen=True, slots=True)
class ExprStmt(Stmt):
    value: Expr


@dataclass(frozen=True, slots=True)
class Return(Stmt):
    value: Expr


@dataclass(frozen=True, slots=True)
class Branch:
    offset: int
    condition: Expr | None
    body: tuple[Stmt, ...]


@dataclass(frozen=True, slots=True)
class If(Stmt):
    branches: tuple[Branch, ...]


@dataclass(frozen=True, slots=True)
class For(Stmt):
    variable: str
    count: Expr
    body: tuple[Stmt, ...]


@dataclass(frozen=True, slots=True)
class Continue(Stmt):
    pass


@dataclass(frozen=True, slots=True)
class Break(Stmt):
    pass


@dataclass(frozen=True, slots=True)
class Program:
    statements: tuple[Stmt, ...]


AnyStmt = Assign | ExprStmt | Return | If | For | Continue | Break
