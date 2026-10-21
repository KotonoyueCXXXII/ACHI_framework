"""HPL 表达式类型推断。

保守策略：拿不准就记为 ``UNKNOWN``，只有两侧类型都具体且确定不兼容时才报错。
这样既能把“把 Str 传给 Int 参数”这类硬错误挡住，也不会因为 ``Raw`` / 结构别名 /
跨函数句柄而误伤。

推断同时承担三项检查：

* 接口是否存在、参数个数是否正确（category=``api``）
* 实参类型与表达式运算类型（category=``type``）
* ``continue`` / ``break`` 只能在 ``for`` 内（category=``syntax``）
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from achi.api import ApiCatalog, Signature
from achi.errors import Diagnostic
from achi.text import column_at, line_at
from .ast import (
    Assign,
    Binary,
    Break,
    Builtin,
    Call,
    Continue,
    Conversion,
    Expr,
    ExprStmt,
    For,
    Identifier,
    If,
    Literal,
    Program,
    Ref,
    Return,
    Stmt,
    Unary,
)
from .types import (
    BOOL,
    DIRTY_RAW,
    FLOAT,
    INT,
    STR,
    UNKNOWN,
    Type,
    definitely_incompatible,
    is_unknown,
)

CATEGORY_API = 'api'
CATEGORY_TYPE = 'type'
CATEGORY_SYNTAX = 'syntax'

_NUMERIC = frozenset({'Int', 'Float', 'Bool'})
_CONVERSION_TYPES = {'int': INT, 'str': STR, 'float': FLOAT, 'bool': BOOL}


@dataclass(frozen=True, slots=True)
class InferenceResult:
    env: Mapping[str, Type]
    diagnostics: tuple[Diagnostic, ...]
    returns: tuple[tuple[int, Type], ...]
    last_statement_type: Type | None


def _type_category(value: Type) -> str:
    if is_unknown(value) or value.name in ('Raw', 'DirtyRaw', 'alias'):
        return 'unknown'
    if value.name == 'union':
        categories = {_type_category(option) for option in value.args}
        return categories.pop() if len(categories) == 1 else 'unknown'
    if value.name in _NUMERIC:
        return 'number'
    if value.name == 'Str':
        return 'str'
    return 'other'


class Inferencer:
    def __init__(
        self,
        catalog: ApiCatalog,
        path: str,
        text: str,
        *,
        allow_ref: bool = False,
        predefined: Mapping[str, Type] | None = None,
        env: Mapping[str, Type] | None = None,
    ):
        self.catalog = catalog
        self.path = path
        self.text = text
        self.allow_ref = allow_ref
        self.env: dict[str, Type] = dict(predefined or {})
        if env:
            self.env.update(env)
        self.diagnostics: list[Diagnostic] = []
        self.returns: list[tuple[int, Type]] = []
        self.last_statement_type: Type | None = None
        self.loop_depth = 0
        self._reported: set[str] = set()

    # -- diagnostics -------------------------------------------------------

    def report(self, offset: int, message: str, category: str) -> None:
        self.diagnostics.append(Diagnostic(
            self.path, message,
            line_at(self.text, offset), column_at(self.text, offset),
            category,
        ))

    def api_error(self, offset: int, message: str) -> None:
        self.report(offset, message, CATEGORY_API)

    def type_error(self, offset: int, message: str) -> None:
        self.report(offset, message, CATEGORY_TYPE)

    # -- statements --------------------------------------------------------

    def run(self, program: Program) -> InferenceResult:
        self.visit_all(program.statements)
        return InferenceResult(
            env=dict(self.env),
            diagnostics=tuple(self.diagnostics),
            returns=tuple(self.returns),
            last_statement_type=self.last_statement_type,
        )

    def visit_all(self, statements: tuple[Stmt, ...]) -> None:
        for statement in statements:
            self.visit(statement)

    def visit(self, statement: Stmt) -> None:
        if isinstance(statement, Assign):
            self.env[statement.target] = self.infer(statement.value)
            self.last_statement_type = None
            return
        if isinstance(statement, ExprStmt):
            value_type = self.infer(statement.value)
            self.last_statement_type = value_type
            return
        if isinstance(statement, Return):
            value_type = self.infer(statement.value)
            self.returns.append((statement.offset, value_type))
            self.last_statement_type = None
            return
        if isinstance(statement, If):
            self.visit_if(statement)
            self.last_statement_type = None
            return
        if isinstance(statement, For):
            self.visit_for(statement)
            self.last_statement_type = None
            return
        if isinstance(statement, (Continue, Break)):
            if self.loop_depth == 0:
                keyword = 'continue' if isinstance(statement, Continue) else 'break'
                self.report(statement.offset,
                            f'{keyword} 只能写在 for 循环内', CATEGORY_SYNTAX)
            self.last_statement_type = None
            return

    def visit_if(self, statement: If) -> None:
        before = dict(self.env)
        live_envs: list[dict[str, Type]] = []
        has_else = False
        for branch in statement.branches:
            self.env = dict(before)
            if branch.condition is not None:
                self.infer(branch.condition)
            else:
                has_else = True
            self.visit_all(branch.body)
            if not _block_terminates(branch.body):
                live_envs.append(dict(self.env))
        if not has_else:
            live_envs.append(dict(before))
        self.env = _join(before, live_envs) if live_envs else dict(before)

    def visit_for(self, statement: For) -> None:
        count_type = self.infer(statement.count)
        if not (count_type is INT or is_unknown(count_type)
                or count_type.name in ('Raw', 'alias')):
            self.type_error(
                statement.count.offset,
                f'for 循环次数必须是 Int，实际是 {count_type}')
        before = dict(self.env)
        self.env = dict(before)
        self.env[statement.variable] = INT
        self.loop_depth += 1
        self.visit_all(statement.body)
        self.loop_depth -= 1
        body_env = dict(self.env)
        self.env = _join(before, [dict(before), body_env])

    # -- expressions -------------------------------------------------------

    def infer(self, expression: Expr) -> Type:
        if isinstance(expression, Literal):
            return {'int': INT, 'float': FLOAT, 'str': STR, 'bool': BOOL}[
                expression.kind]
        if isinstance(expression, Identifier):
            return self.infer_identifier(expression)
        if isinstance(expression, Conversion):
            self.infer(expression.argument)
            return _CONVERSION_TYPES[expression.name]
        if isinstance(expression, Call):
            return self.infer_call(expression)
        if isinstance(expression, Builtin):
            return self.infer_builtin(expression)
        if isinstance(expression, Ref):
            return self.infer_ref(expression)
        if isinstance(expression, Unary):
            return self.infer_unary(expression)
        if isinstance(expression, Binary):
            return self.infer_binary(expression)
        return UNKNOWN

    def infer_identifier(self, expression: Identifier) -> Type:
        name = expression.name
        if name in self.env:
            return self.env[name]
        if name not in self._reported:
            self._reported.add(name)
            self.type_error(expression.offset, f"变量 '{name}' 在使用前未赋值")
        return UNKNOWN

    def infer_call(self, call: Call) -> Type:
        signature = self.catalog.lookup(call.module, call.function)
        argument_types = [self.infer(argument) for argument in call.args]
        if signature is None:
            self.api_error(
                call.offset,
                f'接口 {call.qualified_name} 不存在（见 LANGUAGE/04a–04c 签名表）',
            )
            return UNKNOWN
        if call.qualified_name == 'maps.new' and not argument_types:
            self.api_error(
                call.offset,
                'maps.new 的 ordered 参数必须显式传入（如 False），'
                '否则键值错位（07 §5）',
            )
        self.check_arity(call, signature, len(argument_types))
        self.check_arguments(call, signature, argument_types)
        if (call.qualified_name == 'tuple.get' and call.args
                and isinstance(call.args[0], Identifier)
                and call.args[0].name == 'args'):
            return DIRTY_RAW
        return signature.returns

    def check_arity(self, call: Call, signature: Signature, actual: int) -> None:
        required = signature.required_count
        maximum = None if signature.variadic else len(signature.params)
        if actual >= required and (maximum is None or actual <= maximum):
            return
        if maximum is None:
            expected = f'>={required} 个'
        elif required == maximum:
            expected = f'{required} 个'
        else:
            expected = f'{required}~{maximum} 个'
        self.api_error(
            call.offset,
            f'接口 {signature.qualified_name} 参数个数不对：'
            f'期望 {expected}，实际传入 {actual} 个',
        )

    def check_arguments(
        self, call: Call, signature: Signature, argument_types: list[Type],
    ) -> None:
        if not signature.params:
            return
        for index, actual_type in enumerate(argument_types):
            if index < len(signature.params):
                param = signature.params[index]
            elif signature.variadic:
                param = signature.params[-1]
            else:
                continue
            if definitely_incompatible(param.type, actual_type):
                self.type_error(
                    call.args[index].offset,
                    f'接口 {signature.qualified_name} 的第 {index + 1} 个参数'
                    f'（{param.name}）应为 {param.type}，实际是 {actual_type}',
                )

    def infer_builtin(self, builtin: Builtin) -> Type:
        argument_types = [self.infer(argument) for argument in builtin.args]
        if builtin.kind in ('command', 'selector'):
            if definitely_incompatible(STR, argument_types[0]):
                self.type_error(
                    builtin.args[0].offset,
                    f'{{{builtin.kind}, ...}} 的参数必须是 Str，'
                    f'实际是 {argument_types[0]}',
                )
            return INT if builtin.kind == 'command' else STR
        if builtin.kind == 'score':
            for index, argument_type in enumerate(argument_types):
                if definitely_incompatible(STR, argument_type):
                    self.type_error(
                        builtin.args[index].offset,
                        f'{{score, ...}} 的参数必须是 Str，'
                        f'实际是 {argument_type}',
                    )
            return INT
        return UNKNOWN

    def infer_ref(self, ref: Ref) -> Type:
        if not self.allow_ref:
            self.type_error(
                ref.offset,
                '{ref, ...} 仅在表单 onsubmit/oncancel/onerror 回调中可用',
            )
        index_type = self.infer(ref.index)
        if _type_category(index_type) not in ('number', 'unknown'):
            self.type_error(
                ref.index.offset, f'{{ref, ...}} 的索引必须是 Int，'
                                  f'实际是 {index_type}')
        return {'int': INT, 'bool': BOOL, 'float': FLOAT, 'str': STR}[
            ref.value_type]

    def infer_unary(self, expression: Unary) -> Type:
        operand_type = self.infer(expression.operand)
        if expression.operator == 'not':
            return BOOL
        if operand_type in (INT, FLOAT):
            return operand_type
        if operand_type is BOOL:
            return INT
        if _type_category(operand_type) == 'unknown':
            return UNKNOWN
        self.type_error(
            expression.operand.offset,
            f'一元运算符 {expression.operator} 的操作数必须是数值，'
            f'实际是 {operand_type}',
        )
        return UNKNOWN

    def infer_binary(self, expression: Binary) -> Type:
        left = self.infer(expression.left)
        right = self.infer(expression.right)
        operator = expression.operator

        if operator in ('and', 'or'):
            return left if left == right else UNKNOWN
        if operator in ('in', 'not in', '<', '>', '<=', '>=', '==', '!='):
            return BOOL

        left_kind = _type_category(left)
        right_kind = _type_category(right)
        uncertain = left.name == 'union' or right.name == 'union'

        if operator == '+':
            if left_kind == 'str' and right_kind == 'str':
                return STR
            if left_kind == 'number' and right_kind == 'number':
                return UNKNOWN if uncertain else (
                    FLOAT if FLOAT in (left, right) else INT)
            if 'unknown' in (left_kind, right_kind):
                return UNKNOWN
            self.type_error(
                expression.offset,
                f'「+」两侧必须同为 Str 或同为数值，当前是 {left} + {right}',
            )
            return UNKNOWN

        if operator == '*':
            if {left_kind, right_kind} <= {'str', 'number'} and 'str' in {
                    left_kind, right_kind}:
                return STR
            if left_kind == 'number' and right_kind == 'number':
                return UNKNOWN if uncertain else (
                    FLOAT if FLOAT in (left, right) else INT)
            if 'unknown' in (left_kind, right_kind):
                return UNKNOWN
            self.type_error(
                expression.offset,
                f'「*」的操作数必须是数值，或 Str 与 Int，'
                f'当前是 {left} * {right}',
            )
            return UNKNOWN

        if operator == '/':
            if left_kind == 'number' and right_kind == 'number':
                return FLOAT
            if 'unknown' in (left_kind, right_kind):
                return UNKNOWN
            self.type_error(
                expression.offset,
                f'「/」两侧必须是数值，当前是 {left} / {right}',
            )
            return UNKNOWN

        # '-' 或其它算术
        if left_kind == 'number' and right_kind == 'number':
            return UNKNOWN if uncertain else (
                FLOAT if FLOAT in (left, right) else INT)
        if 'unknown' in (left_kind, right_kind):
            return UNKNOWN
        self.type_error(
            expression.offset,
            f'「{operator}」两侧必须是数值，当前是 {left} {operator} {right}',
        )
        return UNKNOWN


def _join(
    before: Mapping[str, Type], branch_envs: list[dict[str, Type]],
) -> dict[str, Type]:
    """合并分支环境：所有分支都定义且类型一致才保留，否则降为未知。"""
    names: set[str] = set()
    for env in branch_envs:
        names.update(env)
    result: dict[str, Type] = {}
    for name in names:
        if all(name in env for env in branch_envs):
            types = {env[name] for env in branch_envs}
            result[name] = types.pop() if len(types) == 1 else UNKNOWN
        elif name in before:
            result[name] = UNKNOWN
    return result


def _block_terminates(statements: tuple[Stmt, ...]) -> bool:
    """块是否在所有路径上终止（return / continue / break）。"""
    for statement in statements:
        if isinstance(statement, (Return, Continue, Break)):
            return True
        if isinstance(statement, If):
            has_else = any(
                branch.condition is None for branch in statement.branches)
            if has_else and all(
                    _block_terminates(branch.body)
                    for branch in statement.branches):
                return True
    return False


def infer_program(
    program: Program,
    catalog: ApiCatalog,
    path: str,
    text: str,
    *,
    allow_ref: bool = False,
    predefined: Mapping[str, Type] | None = None,
    env: Mapping[str, Type] | None = None,
) -> InferenceResult:
    return Inferencer(
        catalog, path, text,
        allow_ref=allow_ref, predefined=predefined, env=env,
    ).run(program)
