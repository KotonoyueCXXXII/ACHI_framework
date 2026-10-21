"""HPL 词法与语法分析。

语言规则来自 ``LANGUAGE/01_hpl_core.md``，并与上游 form_script 解析器一致：

* 语句分隔符只有物理换行与 ``|``
* ``if`` / ``elif`` / ``else`` / ``fi``，``for`` / ``rof``
* 表达式优先级：``or`` < ``and`` < ``not`` < 比较 < ``+ -`` < ``* /`` < 一元
* 比较不可连写；``return`` 必须有表达式；不支持多值返回/解包
* 内建表达式只有 ``{func}`` / ``{command}`` / ``{selector}`` / ``{score}`` / ``{ref}``

解析失败抛 :class:`SourceError`，位置指回源码原文（注释已按等长空格遮蔽）。
"""

from __future__ import annotations

from .ast import (
    Assign,
    Binary,
    Branch,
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
from achi.errors import SourceError
from achi.text import column_at, line_at, mask_comments

CONVERSIONS = frozenset({'int', 'str', 'float', 'bool'})
BASE_TYPES = frozenset({'int', 'str', 'float', 'bool'})
RESERVED = frozenset({
    'if', 'elif', 'else', 'fi', 'for', 'rof', 'return', 'continue', 'break',
    'and', 'or', 'not', 'in', 'True', 'False',
    'func', 'command', 'selector', 'score', 'ref',
})
COMPARISONS = frozenset({'<', '>', '<=', '>=', '==', '!='})
_STATEMENT_END = frozenset({'if', 'elif', 'else', 'fi', 'for', 'rof'})


class TokenKind:
    WORD = 'word'
    NUMBER = 'number'
    STRING = 'string'
    OP = 'op'
    SEP = 'sep'
    EOF = 'eof'


class Token:
    __slots__ = ('kind', 'value', 'offset')

    def __init__(self, kind: str, value: str, offset: int):
        self.kind = kind
        self.value = value
        self.offset = offset

    def __repr__(self) -> str:
        return f'Token({self.kind}, {self.value!r}, {self.offset})'


def tokenize(text: str, path: str) -> list[Token]:
    """把源码切成 token；``text`` 需已遮蔽注释。"""
    tokens: list[Token] = []
    index = 0
    length = len(text)

    while index < length:
        char = text[index]

        if char in ' \t\r':
            index += 1
            continue
        if char == '\n' or char == '|':
            tokens.append(Token(TokenKind.SEP, char, index))
            index += 1
            continue
        if char == "'":
            end = _string_end(text, index)
            if end == -1:
                raise _error(path, text, index, '字符串缺少配对的单引号')
            tokens.append(Token(TokenKind.STRING, text[index + 1:end - 1], index))
            index = end
            continue
        if char.isdigit():
            end = index + 1
            while end < length and text[end].isdigit():
                end += 1
            if end < length and text[end] == '.' and end + 1 < length \
                    and text[end + 1].isdigit():
                end += 2
                while end < length and text[end].isdigit():
                    end += 1
            tokens.append(Token(TokenKind.NUMBER, text[index:end], index))
            index = end
            continue
        if char.isalpha() or char == '_':
            end = index + 1
            while end < length and (text[end].isalnum() or text[end] == '_'):
                end += 1
            tokens.append(Token(TokenKind.WORD, text[index:end], index))
            index = end
            continue

        pair = text[index:index + 2]
        if pair in ('==', '!=', '<=', '>='):
            tokens.append(Token(TokenKind.OP, pair, index))
            index += 2
            continue
        if char in '+-*/<>=!(),:.{}':
            if char == '!':
                raise _error(path, text, index, "不支持的运算符 '!'；不等号请写成 !=")
            tokens.append(Token(TokenKind.OP, char, index))
            index += 1
            continue

        raise _error(path, text, index, f'无法识别的字符 {char!r}')

    tokens.append(Token(TokenKind.EOF, '', length))
    return tokens


def _string_end(text: str, start: int) -> int:
    index = start + 1
    length = len(text)
    while index < length:
        char = text[index]
        if char == '\\':
            index += 2
            continue
        if char == "'":
            return index + 1
        index += 1
    return -1


def _error(path: str, text: str, offset: int, message: str) -> SourceError:
    return SourceError(path, message, line_at(text, offset),
                       column_at(text, offset))


class Parser:
    def __init__(self, text: str, path: str = '<source>'):
        self.path = path
        self.text = mask_comments(text)
        self.tokens = tokenize(self.text, path)
        self.position = 0

    # -- token helpers -----------------------------------------------------

    def peek(self, distance: int = 0) -> Token:
        return self.tokens[min(self.position + distance, len(self.tokens) - 1)]

    def advance(self) -> Token:
        token = self.peek()
        if token.kind != TokenKind.EOF:
            self.position += 1
        return token

    def at(self, value: str) -> bool:
        token = self.peek()
        return token.kind in (TokenKind.OP, TokenKind.WORD) and token.value == value

    def at_word(self, value: str) -> bool:
        token = self.peek()
        return token.kind == TokenKind.WORD and token.value == value

    def at_sep(self) -> bool:
        return self.peek().kind == TokenKind.SEP

    def at_eof(self) -> bool:
        return self.peek().kind == TokenKind.EOF

    def skip_seps(self) -> None:
        while self.at_sep():
            self.advance()

    def expect(self, value: str, message: str) -> Token:
        if not self.at(value):
            self.fail(message)
        return self.advance()

    def expect_word(self, message: str) -> Token:
        token = self.peek()
        if token.kind != TokenKind.WORD:
            self.fail(message)
        return self.advance()

    def fail(self, message: str, offset: int | None = None) -> None:
        raise _error(self.path, self.text,
                     self.peek().offset if offset is None else offset, message)

    def expect_header_end(self, owner: str) -> None:
        if not self.at_sep():
            self.fail(f'{owner} 语句的 : 后要换行或写 |')
        self.skip_seps()

    # -- program / statements ---------------------------------------------

    def parse(self) -> Program:
        statements: list[Stmt] = []
        self.skip_seps()
        while not self.at_eof():
            statements.append(self.parse_statement())
            if not self.at_eof() and not self.at_sep():
                self.fail('语句之间要用换行或 | 分隔')
            self.skip_seps()
        return Program(tuple(statements))

    def parse_statement(self) -> Stmt:
        token = self.peek()

        if token.kind == TokenKind.WORD:
            if token.value == 'if':
                return self.parse_if()
            if token.value == 'for':
                return self.parse_for()
            if token.value == 'return':
                return self.parse_return()
            if token.value in ('continue', 'break'):
                self.advance()
                return (Continue if token.value == 'continue' else Break)(token.offset)
            if token.value in ('elif', 'else', 'fi', 'rof'):
                self.fail(f'多余的 {token.value}')
            if self.peek(1).kind == TokenKind.OP and self.peek(1).value == '=':
                return self.parse_assign()

        return ExprStmt(token.offset, self.parse_expression())

    def parse_assign(self) -> Assign:
        target = self.advance()
        if target.value in RESERVED or target.value in CONVERSIONS:
            self.fail(f'变量名不能使用保留字 {target.value}', target.offset)
        self.expect('=', '赋值语句要在变量名后写 =')
        value = self.parse_expression()
        if self.at(','):
            self.fail('HPL 不支持多值赋值/解包；请用 tuple.get 逐项读取')
        return Assign(target.offset, target.value, value)

    def parse_return(self) -> Return:
        start = self.advance()
        if self.at_sep() or self.at_eof():
            self.fail('return 后必须有表达式（HPL 不支持裸 return）')
        value = self.parse_expression()
        if self.at(','):
            self.fail('HPL 不支持多值 return；请用 tuple.new 构造并返回句柄')
        return Return(start.offset, value)

    def parse_if(self) -> If:
        start = self.advance()
        branches: list[Branch] = []
        condition = self.parse_expression()
        self.expect(':', 'if 条件后要写 :')
        self.expect_header_end('if')
        branches.append(Branch(
            start.offset, condition,
            self.parse_block(('elif', 'else', 'fi'), 'if', 'fi')))

        while self.at_word('elif'):
            token = self.advance()
            condition = self.parse_expression()
            self.expect(':', 'elif 条件后要写 :')
            self.expect_header_end('elif')
            branches.append(Branch(
                token.offset, condition,
                self.parse_block(('elif', 'else', 'fi'), 'if', 'fi')))

        if self.at_word('else'):
            token = self.advance()
            self.expect(':', 'else 后要写 :')
            self.expect_header_end('else')
            branches.append(Branch(
                token.offset, None, self.parse_block(('fi',), 'if', 'fi')))

        self.expect('fi', 'if 语句缺少 fi')
        return If(start.offset, tuple(branches))

    def parse_for(self) -> For:
        start = self.advance()
        variable = self.expect_word('for 循环缺少循环变量')
        if variable.value in RESERVED or variable.value in CONVERSIONS:
            self.fail(f'循环变量不能使用保留字 {variable.value}', variable.offset)
        self.expect(',', 'for 循环要在变量后写 ,')
        count = self.parse_expression()
        self.expect(':', 'for 循环的次数表达式后要写 :')
        self.expect_header_end('for')
        body = self.parse_block(('rof',), 'for', 'rof')
        self.expect('rof', 'for 循环缺少 rof')
        return For(start.offset, variable.value, count, body)

    def parse_block(
        self, stops: tuple[str, ...], owner: str, terminator: str,
    ) -> tuple[Stmt, ...]:
        body: list[Stmt] = []
        self.skip_seps()
        while True:
            if self.at_eof():
                self.fail(f'{owner} 语句缺少结束标记 {terminator}')
            token = self.peek()
            if token.kind == TokenKind.WORD and token.value in stops:
                break
            body.append(self.parse_statement())
            if self.at_eof():
                self.fail(f'{owner} 语句缺少结束标记 {terminator}')
            if not self.at_sep():
                self.fail('语句之间要用换行或 | 分隔')
            self.skip_seps()
        return tuple(body)

    # -- expressions -------------------------------------------------------

    def parse_expression(self) -> Expr:
        return self.parse_or()

    def parse_or(self) -> Expr:
        left = self.parse_and()
        while self.at_word('or'):
            token = self.advance()
            left = Binary(token.offset, 'or', left, self.parse_and())
        return left

    def parse_and(self) -> Expr:
        left = self.parse_not()
        while self.at_word('and'):
            token = self.advance()
            left = Binary(token.offset, 'and', left, self.parse_not())
        return left

    def parse_not(self) -> Expr:
        if self.at_word('not'):
            token = self.advance()
            return Unary(token.offset, 'not', self.parse_not())
        return self.parse_comparison()

    def parse_comparison(self) -> Expr:
        left = self.parse_additive()
        operator = None
        offset = None

        token = self.peek()
        if token.kind == TokenKind.OP and token.value in COMPARISONS:
            operator = token.value
            offset = token.offset
            self.advance()
        elif self.at_word('in'):
            operator = 'in'
            offset = self.advance().offset
        elif self.at_word('not') and self.peek(1).kind == TokenKind.WORD \
                and self.peek(1).value == 'in':
            offset = self.advance().offset
            self.advance()
            operator = 'not in'
        else:
            return left

        right = self.parse_additive()
        if self._at_comparison():
            self.fail('比较不能连写（HPL 不支持链式比较）')
        return Binary(offset, operator, left, right)

    def _at_comparison(self) -> bool:
        token = self.peek()
        return ((token.kind == TokenKind.OP and token.value in COMPARISONS)
                or self.at_word('in')
                or (self.at_word('not') and self.peek(1).kind == TokenKind.WORD
                    and self.peek(1).value == 'in'))

    def parse_additive(self) -> Expr:
        left = self.parse_multiplicative()
        while self.at('+') or self.at('-'):
            token = self.advance()
            left = Binary(token.offset, token.value, left,
                          self.parse_multiplicative())
        return left

    def parse_multiplicative(self) -> Expr:
        left = self.parse_unary()
        while self.at('*') or self.at('/'):
            token = self.advance()
            left = Binary(token.offset, token.value, left, self.parse_unary())
        return left

    def parse_unary(self) -> Expr:
        if self.at('-') or self.at('+'):
            token = self.advance()
            operator = 'neg' if token.value == '-' else 'pos'
            return Unary(token.offset, operator, self.parse_unary())
        return self.parse_primary()

    def parse_primary(self) -> Expr:
        token = self.peek()

        if token.kind == TokenKind.NUMBER:
            self.advance()
            if '.' in token.value:
                return Literal(token.offset, 'float', float(token.value))
            return Literal(token.offset, 'int', int(token.value))

        if token.kind == TokenKind.STRING:
            self.advance()
            return Literal(token.offset, 'str', token.value)

        if token.kind == TokenKind.WORD:
            if token.value in ('True', 'False'):
                self.advance()
                return Literal(token.offset, 'bool', token.value == 'True')
            if self.peek(1).kind == TokenKind.OP and self.peek(1).value == '(':
                return self.parse_conversion()
            if token.value in RESERVED:
                self.fail(f'表达式位置不能使用关键字 {token.value}')
            if token.value in CONVERSIONS:
                self.fail(f'{token.value} 是转换函数，后面要写 (')
            self.advance()
            return Identifier(token.offset, token.value)

        if self.at('('):
            self.advance()
            expression = self.parse_expression()
            self.expect(')', '缺少配对的 )')
            return expression

        if self.at('{'):
            return self.parse_builtin()

        self.fail(f'无法解析的表达式 {token.value or token.kind}')

    def parse_conversion(self) -> Conversion:
        name = self.advance()
        self.expect('(', f'{name.value} 后要写 (')
        if name.value not in CONVERSIONS:
            self.fail(f'未知的转换函数 {name.value}()；内置接口须写成 {{func, 模块.函数(...)}}',
                      name.offset)
        argument = self.parse_expression()
        self.expect(')', '转换函数缺少配对的 )')
        return Conversion(name.offset, name.value, argument)

    def parse_builtin(self) -> Expr:
        start = self.expect('{', '内建表达式缺少 {')
        kind_token = self.expect_word('{ 后要写内建表达式类型（func/command/selector/score/ref）')
        kind = kind_token.value
        self.expect(',', '内建表达式类型后要写 ,')

        if kind == 'func':
            expression = self.parse_func_call(start.offset)
            self.expect('}', '{func, ...} 缺少配对的 }')
            return expression

        if kind in ('command', 'selector'):
            argument = self.parse_expression()
            self.expect('}', f'{{{kind}, ...}} 缺少配对的 }}')
            return Builtin(start.offset, kind, (argument,))

        if kind == 'score':
            target = self.parse_expression()
            self.expect(',', '{score, ...} 缺少第二个参数')
            scoreboard = self.parse_expression()
            self.expect('}', '{score, ...} 缺少配对的 }')
            return Builtin(start.offset, 'score', (target, scoreboard))

        if kind == 'ref':
            value_type = self.expect_word('{ref, ...} 缺少取值类型')
            if value_type.value not in BASE_TYPES:
                self.fail(
                    '{ref, ...} 的取值类型只能是 int/bool/float/str',
                    value_type.offset)
            self.expect(',', '{ref, ...} 类型后要写 ,')
            index = self.parse_expression()
            self.expect('}', '{ref, ...} 缺少配对的 }')
            return Ref(start.offset, value_type.value, index)

        self.fail(f'未知的内建表达式类型 {kind}；'
                  '只支持 func/command/selector/score/ref', kind_token.offset)

    def parse_func_call(self, offset: int) -> Call:
        first = self.expect_word('{func, ...} 缺少函数名')
        module: str | None = None
        function = first.value

        if self.at('.'):
            self.advance()
            module = function
            second = self.expect_word('模块名后缺少函数名')
            function = second.value

        args: list[Expr] = []
        self.expect('(', f'{function} 后要写 (')
        if not self.at(')'):
            args.append(self.parse_expression())
            while self.at(','):
                self.advance()
                args.append(self.parse_expression())
        self.expect(')', f'{function}(...) 缺少配对的 )')
        return Call(offset, module, function, tuple(args))


def parse(text: str, path: str = '<source>') -> Program:
    """解析一段 HPL 代码。"""
    return Parser(text, path).parse()
