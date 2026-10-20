"""HPL 类型系统与签名类型解析。

类型标注统一为 PascalCase：``Int`` / ``Bool`` / ``Float`` / ``Str`` / ``Any`` /
``Raw`` / ``DirtyRaw`` / ``None`` / ``Ptr[T]`` / ``Slice[T]`` / ``Map[K, V]`` /
``Tuple[...]``，联合用 ``/`` 分隔。为兼容旧文档，也接受 ``int`` / ``bool`` /
``float`` / ``str`` 这几个小写别名，并归一化为 PascalCase。

``DirtyRaw = Raw / Ptr``：既可能是干净直接值，也可能是句柄。它不包含 ``None``；
``None`` 只能与 ``None`` / ``Any`` 兼容。``Raw``、``Ptr``、``None`` 两两确定互斥，
检查器会报错；``DirtyRaw`` 传给 ``Raw`` / ``Ptr`` 时因无法证明具体是哪一种而放行。

结构别名（``Pos`` / ``ItemDict`` 等）保留为 ``alias``，不做展开——参与比较时
按“未知结构”处理，避免误报。
"""

from __future__ import annotations

from dataclasses import dataclass

BASE_NAMES = frozenset({'Int', 'Bool', 'Float', 'Str'})
CONTAINER_NAMES = frozenset({'Ptr', 'Slice', 'Map', 'Tuple', 'Set', 'union'})

_LEGACY_BASE_NAMES = {
    'int': 'Int', 'bool': 'Bool', 'float': 'Float', 'str': 'Str',
}


@dataclass(frozen=True, slots=True)
class Type:
    name: str
    args: tuple[Type, ...] = ()

    def __str__(self) -> str:
        if self.name == 'alias':
            return self.args[0].name
        if self.name == 'union':
            return ' / '.join(str(arg) for arg in self.args)
        if not self.args:
            return self.name
        return f'{self.name}[{", ".join(str(arg) for arg in self.args)}]'


INT = Type('Int')
BOOL = Type('Bool')
FLOAT = Type('Float')
STR = Type('Str')
NONE = Type('None')
ANY = Type('Any')
RAW = Type('Raw')
DIRTY_RAW = Type('DirtyRaw')
PTR = Type('Ptr')
UNKNOWN = Type('UNKNOWN')


def ptr(inner: Type) -> Type:
    return Type('Ptr', (inner,))


def union(*options: Type) -> Type:
    flat: list[Type] = []
    for option in options:
        if option.name == 'union':
            flat.extend(option.args)
        else:
            flat.append(option)
    return flat[0] if len(flat) == 1 else Type('union', tuple(flat))


def _resolve_atom(name: str, args: tuple[Type, ...]) -> Type:
    name = _LEGACY_BASE_NAMES.get(name, name)
    if name == 'Int':
        return INT
    if name == 'Bool':
        return BOOL
    if name == 'Float':
        return FLOAT
    if name == 'Str':
        return STR
    if name == 'None':
        return NONE
    if name == 'Any':
        return ANY
    if name == 'Raw':
        return RAW
    if name == 'DirtyRaw':
        return DIRTY_RAW
    if name in ('Ptr', 'Slice', 'Set', 'Map', 'Tuple'):
        return Type(name, args)
    return Type('alias', (Type(name),))


class _TypeParser:
    def __init__(self, text: str):
        self.text = text
        self.index = 0

    def parse(self) -> Type:
        value = self.union()
        self._skip()
        if self.index != len(self.text):
            raise ValueError(f'无法解析类型：{self.text}')
        return value

    def union(self) -> Type:
        options = [self.atom()]
        while self._eat('/'):
            options.append(self.atom())
        return union(*options)

    def atom(self) -> Type:
        self._skip()
        name = self._identifier()
        args: list[Type] = []
        if self._eat('['):
            args.append(self.union())
            while self._eat(','):
                args.append(self.union())
            self._expect(']')
        return _resolve_atom(name, tuple(args))

    def _identifier(self) -> str:
        start = self.index
        while self.index < len(self.text) and (
                self.text[self.index].isalnum() or self.text[self.index] == '_'):
            self.index += 1
        if start == self.index:
            raise ValueError(f'无法解析类型：{self.text}')
        return self.text[start:self.index]

    def _skip(self) -> None:
        while self.index < len(self.text) and self.text[self.index] == ' ':
            self.index += 1

    def _eat(self, char: str) -> bool:
        self._skip()
        if self.index < len(self.text) and self.text[self.index] == char:
            self.index += 1
            return True
        return False

    def _expect(self, char: str) -> None:
        if not self._eat(char):
            raise ValueError(f'无法解析类型：{self.text}')


def parse_type(text: str) -> Type:
    """解析签名中的类型表达式。"""
    return _TypeParser(text.strip()).parse()


def is_unknown(value: Type) -> bool:
    return value is UNKNOWN or value.name in ('Any', 'UNKNOWN')


def compatible(expected: Type, actual: Type) -> bool:
    """``actual`` 能否作为 ``expected`` 使用（宽松：未知类型一律放行）。"""
    if is_unknown(expected) or is_unknown(actual):
        return True
    if expected.name == 'union':
        return any(compatible(option, actual) for option in expected.args)
    if actual.name == 'union':
        return any(compatible(expected, option) for option in actual.args)
    if expected.name == 'alias' or actual.name == 'alias':
        return True
    if expected.name == 'DirtyRaw':
        if actual.name == 'union':
            return any(compatible(expected, option) for option in actual.args)
        return actual.name in BASE_NAMES or actual.name in (
            'Raw', 'Ptr', 'DirtyRaw')
    if actual.name == 'DirtyRaw':
        return expected.name == 'DirtyRaw'
    if expected.name == 'Raw':
        return actual.name in BASE_NAMES
    if expected.name == 'Float' and actual.name == 'Int':
        return True  # Python 语义：Int 可安全用于 Float 位置
    if expected.name != actual.name:
        return False
    if not expected.args or not actual.args:
        return True
    if len(expected.args) != len(actual.args):
        return True
    return all(compatible(left, right)
               for left, right in zip(expected.args, actual.args))


def is_concrete(value: Type) -> bool:
    """是否足以做出“确定不兼容”的判断（排除 Any / 别名 / 未知）。"""
    if is_unknown(value) or value.name in ('Any', 'Raw', 'DirtyRaw', 'alias'):
        return False
    if value.name == 'union':
        return all(is_concrete(option) for option in value.args)
    if value.name in BASE_NAMES or value.name == 'None':
        return True
    return all(is_concrete(arg) for arg in value.args)


def definitely_incompatible(expected: Type, actual: Type) -> bool:
    if compatible(expected, actual):
        return False

    # Raw / DirtyRaw / Ptr / None 之间的几组确定互斥关系。
    if expected.name == 'Raw' and actual.name in ('Ptr', 'None'):
        return True
    if expected.name == 'Ptr' and actual.name in ('Raw', 'None'):
        return True
    if expected.name == 'None' and actual.name in ('Raw', 'Ptr', 'DirtyRaw'):
        return True
    if expected.name == 'DirtyRaw' and actual.name == 'None':
        return True

    return is_concrete(expected) and is_concrete(actual)
