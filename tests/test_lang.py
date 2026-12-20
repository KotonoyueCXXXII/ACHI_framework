"""HPL 词法/语法/类型检查。"""

from __future__ import annotations

import unittest
from pathlib import Path

from achi.checks.language import analyze_language
from achi.errors import SourceError
from achi.lang.ast import Assign, Binary, Call, If, Literal, Ref, Unary
from achi.lang.infer import infer_program
from achi.lang.parser import parse
from achi.lang.types import ANY, RAW
from achi.build.manifest import Manifest
from achi.paths import Project
from tests.support import api_catalog, workspace_tempdir


class ParserTests(unittest.TestCase):
    def parse(self, source: str):
        return parse(source, '<test>')

    def test_arithmetic_precedence(self):
        statement = self.parse('a = 1 + 2 * 3').statements[0]
        self.assertIsInstance(statement, Assign)
        self.assertIsInstance(statement.value, Binary)
        self.assertEqual(statement.value.operator, '+')
        self.assertIsInstance(statement.value.right, Binary)
        self.assertEqual(statement.value.right.operator, '*')

    def test_not_and_or(self):
        statement = self.parse('x = not True and False').statements[0]
        self.assertIsInstance(statement.value, Binary)
        self.assertEqual(statement.value.operator, 'and')
        self.assertIsInstance(statement.value.left, Unary)

    def test_if_elif_else(self):
        program = self.parse(
            'if a == 1: | return True | elif a == 2: | return False | '
            'else: | return True | fi')
        statement = program.statements[0]
        self.assertIsInstance(statement, If)
        self.assertEqual(len(statement.branches), 3)
        self.assertIsNone(statement.branches[-1].condition)

    def test_for_loop(self):
        program = self.parse('for i, 3: | _ = i | rof')
        self.assertEqual(program.statements[0].variable, 'i')

    def test_conversion_and_builtin(self):
        program = self.parse(
            "x = int('1')\ny = {func, maps.new(False)}\nz = {ref, str, 0}")
        call = program.statements[1].value
        self.assertIsInstance(call, Call)
        self.assertEqual(call.qualified_name, 'maps.new')
        self.assertIsInstance(program.statements[2].value, Ref)

    def test_string_can_contain_pipe_and_newline(self):
        program = self.parse("x = 'a|b\nc'\nreturn x")
        self.assertIsInstance(program.statements[0].value, Literal)
        self.assertEqual(len(program.statements), 2)

    def test_not_in(self):
        program = self.parse("x = 1 not in 'abc'")
        self.assertEqual(program.statements[0].value.operator, 'not in')

    def test_bare_return_rejected(self):
        with self.assertRaises(SourceError) as caught:
            parse('return', '<test>')
        self.assertIn('不支持裸 return', str(caught.exception))

    def test_multi_return_rejected(self):
        with self.assertRaises(SourceError) as caught:
            parse('return 1, 2', '<test>')
        self.assertIn('不支持多值 return', str(caught.exception))

    def test_chained_comparison_rejected(self):
        with self.assertRaises(SourceError) as caught:
            parse('x = 1 < 2 < 3', '<test>')
        self.assertIn('比较不能连写', str(caught.exception))

    def test_missing_fi(self):
        with self.assertRaises(SourceError) as caught:
            parse('if x: | return True', '<test>')
        self.assertIn('if 语句缺少结束标记 fi', str(caught.exception))

    def test_stray_elif(self):
        with self.assertRaises(SourceError) as caught:
            parse('elif x:', '<test>')
        self.assertIn('多余的 elif', str(caught.exception))

    def test_unknown_function_call(self):
        with self.assertRaises(SourceError) as caught:
            parse('x = do_something(1)', '<test>')
        self.assertIn('未知的转换函数', str(caught.exception))

    def test_reserved_word_as_assignment_target(self):
        with self.assertRaises(SourceError) as caught:
            parse('True = 1', '<test>')
        self.assertIn('变量名不能使用保留字', str(caught.exception))

    def test_conversion_without_parentheses(self):
        with self.assertRaises(SourceError) as caught:
            parse('x = int', '<test>')
        self.assertIn('转换函数', str(caught.exception))


class InferTests(unittest.TestCase):
    def infer(self, source: str, **kwargs):
        return infer_program(
            parse(source, '<test>'), api_catalog(), '<test>', source, **kwargs)

    def messages(self, source: str, **kwargs) -> list[str]:
        return [diagnostic.message
                for diagnostic in self.infer(source, **kwargs).diagnostics]

    def test_unknown_api(self):
        messages = self.messages('x = {func, mapz.new(False)}')
        self.assertTrue(any('mapz.new 不存在' in m for m in messages))

    def test_wrong_arity(self):
        messages = self.messages('m = {func, maps.new(False)}\nx = {func, maps.set(m, 1)}')
        self.assertTrue(any('参数个数不对' in m for m in messages))

    def test_wrong_argument_type(self):
        messages = self.messages(
            "x = {func, strings.replace('a', 1, 'b')}")
        self.assertTrue(any('应为 Str，实际是 Int' in m for m in messages))

    def test_builtin_return_type_is_tracked_to_variable(self):
        source = (
            "level = {func, world.GetLevelId()}\n"
            "p = {func, entity.GetExtraData(level, 'k')}\n"
            "return p\n"
        )
        messages = self.messages(source)
        self.assertTrue(any('（entityId）应为 Str，实际是 Ptr[Str]' in m
                            for m in messages), messages)

    def test_builtin_result_feeds_next_builtin(self):
        source = (
            "count = {func, slices.length({func, world.GetPlayerList()})}\n"
            "code = {func, strings.sub('abcd', count, count)}\n"
            "return code\n"
        )
        self.assertEqual(self.messages(source), [])

    def test_function_call_first_argument_must_be_str(self):
        messages = self.messages('x = {func, function.call(1)}')
        self.assertTrue(any('（funcName）应为 Str，实际是 Int' in m
                            for m in messages), messages)

    def test_function_call_args_and_return_are_raw(self):
        source = (
            "p = {func, maps.new(False)}\n"
            "x = {func, function.call('foo', 1, 'a', True, p)}\n"
            "y = {func, strings.replace(x, 'a', 'b')}\n"
            "return y\n"
        )
        result = self.infer(source)
        messages = [diagnostic.message for diagnostic in result.diagnostics]
        self.assertEqual(messages, [])
        self.assertEqual(result.env['x'], RAW)

    def test_undefined_variable(self):
        self.assertTrue(any('变量' in m for m in self.messages('y = x + 1')))

    def test_plus_mixing_string_and_number(self):
        self.assertTrue(any('两侧必须同为 Str' in m
                            for m in self.messages("x = 1 + 'a'")))

    def test_ref_outside_form_callback(self):
        self.assertTrue(any('仅在表单' in m
                            for m in self.messages('x = {ref, str, 0}')))

    def test_break_outside_loop(self):
        self.assertTrue(any('只能写在 for 循环内' in m
                            for m in self.messages('break')))

    def test_for_count_must_be_int(self):
        self.assertTrue(any('必须是 Int' in m
                            for m in self.messages('for i, 1.5: | return True | rof')))

    def test_branch_that_returns_does_not_join(self):
        source = (
            'if c: | x = 1 | elif d: | x = 2 | else: | return True | fi\n'
            'return x\n'
        )
        messages = self.messages(source)
        self.assertFalse(any("'x'" in m for m in messages), messages)

    def test_branch_without_else_still_joins(self):
        source = 'if c: | x = 1 | fi\nreturn x\n'
        messages = self.messages(source)
        self.assertTrue(any("'x'" in m for m in messages), messages)

    def test_int_is_accepted_for_float_parameter(self):
        messages = self.messages('x = {func, math.pow(2, 3)}')
        self.assertFalse(any('math.pow' in m for m in messages), messages)

    def test_maps_new_requires_ordered_argument(self):
        messages = self.messages('m = {func, maps.new()}')
        self.assertTrue(any('ordered 参数必须显式传入' in m for m in messages))

    def test_args_is_predefined(self):
        result = self.infer(
            'x = {func, tuple.get(args, 0)}\nreturn x',
            predefined={'args': ANY},
        )
        messages = [diagnostic.message for diagnostic in result.diagnostics]
        self.assertFalse(any('args' in m for m in messages))
        self.assertEqual(result.env['x'], RAW)


class FormLanguageTests(unittest.TestCase):
    def setUp(self):
        self.temp = workspace_tempdir()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def analyze(self, body: str, form_type: str = 'modal'):
        path = self.root / '04_forms' / 'f.hpl'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            '/*\nType:\n  ' + form_type + '\n*/\n' + body, encoding='utf-8')
        manifest = Manifest.load(Project.at(self.root))
        return analyze_language(manifest, api_catalog())

    def messages(self, body: str, form_type: str = 'modal') -> list[str]:
        report = self.analyze(body, form_type)
        return [diagnostic.message
                for diagnostic in report.syntax + report.api + report.types]

    def test_element_onsubmit_variables_visible_to_global_onsubmit(self):
        body = (
            "Input:\n  Text:\n    return 'i'\n"
            '  OnSubmit:\n    msg = {ref, str, 0}\n'
            'OnSubmit:\n  return msg\n'
        )
        messages = self.messages(body)
        self.assertFalse(any("'msg'" in m for m in messages), messages)

    def test_missing_element_onsubmit_variable_is_reported(self):
        body = 'OnSubmit:\n  return msg\n'
        messages = self.messages(body)
        self.assertTrue(any("'msg'" in m for m in messages), messages)

    def test_property_return_type(self):
        messages = self.messages('Title:\n  return 1\n')
        self.assertTrue(any('该属性应返回 Str' in m for m in messages), messages)

    def test_ref_not_allowed_in_property(self):
        messages = self.messages('Title:\n  return {ref, str, 0}\n')
        self.assertTrue(any('仅在表单' in m for m in messages), messages)

    def test_onerror_has_error_variable(self):
        body = (
            'OnSubmit:\n  return True\n'
            'OnError:\n  _ = {func, function.call(\'utils/showError\', error)}\n'
        )
        messages = self.messages(body)
        self.assertFalse(any("'error'" in m for m in messages), messages)


if __name__ == '__main__':
    unittest.main()
