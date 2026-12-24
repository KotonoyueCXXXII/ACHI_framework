"""表单 DSL 解析、校验与指令生成。"""

from __future__ import annotations

import unittest

from achi.errors import SourceError
from achi.forms import FormKind, compile_form, parse_form_doc
from achi.text import compress, escape_hpl_string, quote_command


def compile_doc(doc: str, kind: FormKind = FormKind.LONG, name: str = 'f'):
    return '\n'.join(compile_form(name, kind, doc, '<form>'))


class ParseTests(unittest.TestCase):
    def test_elements_keep_source_order(self):
        document = parse_form_doc(
            'Title:\n  return 1\nButton:\n  Text:\n    return 2\n'
            'Label:\n  Text:\n    return 3\n', '<form>')
        self.assertEqual([el.type for el in document.elements],
                         ['button', 'label'])
        self.assertEqual(document.top['title'].lines, ['return 1'])

    def test_code_block_remembers_first_code_line(self):
        document = parse_form_doc('Title:\n\n  return 1\n', '<form>')
        self.assertEqual(document.top['title'].line, 3)

    def test_key_case_is_enforced(self):
        with self.assertRaises(SourceError) as caught:
            parse_form_doc('title:\n  return 1\n', '<form>')
        self.assertIn('键要统一首字母大写：title: → Title:', str(caught.exception))

    def test_duplicate_top_key(self):
        with self.assertRaises(SourceError) as caught:
            parse_form_doc('Title:\n  return 1\nTitle:\n  return 2\n', '<form>')
        self.assertIn('顶层键 Title: 重复出现', str(caught.exception))

    def test_duplicate_element_property(self):
        doc = 'Input:\n  Text:\n    return 1\n  Text:\n    return 2\n'
        with self.assertRaises(SourceError) as caught:
            parse_form_doc(doc, '<form>')
        self.assertIn('子键 Text: 重复出现', str(caught.exception))

    def test_repeatable_property_is_allowed(self):
        doc = ('Dropdown:\n  Option:\n    return 1\n'
               '  Option:\n    return 2\n')
        document = parse_form_doc(doc, '<form>')
        self.assertEqual(len(document.elements[0].props['option']), 2)

    def test_code_before_key(self):
        with self.assertRaises(SourceError) as caught:
            parse_form_doc('  return 1\n', '<form>')
        self.assertIn('代码行前缺少键', str(caught.exception))


class CompileTests(unittest.TestCase):
    def test_long_form_instructions(self):
        doc = (
            'Title:\n  return \'标题\'\n'
            'Content:\n  return \'正文\'\n'
            'Button:\n  Text:\n    return \'开始\'\n'
            '  OnSelect:\n    _ = {command, \'say hi\'}\n'
            'OnSubmit:\n  return True\n'
        )
        result = compress(compile_doc(doc))
        self.assertIn('customform remove "f"', result)
        self.assertIn('customform add "f" long', result)
        self.assertIn('editlongform "f" title "return \'标题\'"', result)
        self.assertIn('editlongform "f" append button', result)
        self.assertIn('editbutton "f" 0 text "return \'开始\'"', result)
        self.assertIn(
            'customform onsubmit "f" "if {ref, bool, 0}: | '
            '_ = {command, \'say hi\'} | fi | return True"', result)
        self.assertIn('customform save "f"', result)

    def test_default_title_uses_form_name(self):
        result = compile_doc(
            'Button:\n  Text:\n    return \'a\'\n', name='admin/panel')
        self.assertIn(
            'editlongform "admin/panel" title "return \'admin/panel\'"', result)

    def test_special_form_name_is_escaped_in_registration_and_title(self):
        name = 'a\'b"c\\d'
        result = compress(compile_doc(
            'Button:\n  Text:\n    return \'a\'\n', name=name))
        quoted = quote_command(name)
        self.assertIn(f'customform remove {quoted}', result)
        self.assertIn(f'customform add {quoted} long', result)
        self.assertIn(f'customform save {quoted}', result)
        title = f"return '{escape_hpl_string(name)}'"
        self.assertIn(
            f'editlongform {quoted} title {quote_command(title)}', result)

    def test_label_and_header_use_text_property(self):
        doc = (
            'Label:\n  Text:\n    return \'说明\'\n'
            'Header:\n  Text:\n    return \'标题\'\n'
        )
        result = compress(compile_doc(doc))
        self.assertIn('editlabel "f" 0 label "return \'说明\'"', result)
        self.assertIn('editlabel "f" 1 header "return \'标题\'"', result)

    def test_unknown_form_kind(self):
        with self.assertRaises(SourceError) as caught:
            compile_form('f', 'weird', '', '<form>')
        self.assertIn('未知表单类型 weird', str(caught.exception))

    def test_modal_rejects_content(self):
        with self.assertRaises(SourceError) as caught:
            compile_doc('Content:\n  return 1\n', FormKind.MODAL)
        self.assertIn('modal 表单没有 content', str(caught.exception))

    def test_popup_buttons_are_top_level_fields(self):
        doc = (
            'Button1:\n  return \'确定\'\n'
            'Button2:\n  return \'取消\'\n'
            'OnSubmit:\n  return {ref, bool, 1}\n'
        )
        result = compress(compile_doc(doc, FormKind.POPUP))
        self.assertIn('editpopupform "f" button1 "return \'确定\'"', result)
        self.assertIn('editpopupform "f" button2 "return \'取消\'"', result)

    def test_popup_rejects_nested_button_properties(self):
        with self.assertRaises(SourceError) as caught:
            compile_doc(
                'Button1:\n  Text:\n    return \'确定\'\n',
                FormKind.POPUP)
        self.assertIn('Button1: 直接写返回文本的 HPL 代码', str(caught.exception))

    def test_popup_rejects_onselect(self):
        with self.assertRaises(SourceError) as caught:
            compile_doc(
                'Button1:\n  OnSelect:\n    _ = {command, \'say hi\'}\n',
                FormKind.POPUP)
        self.assertIn('不再使用 Text: / OnSelect:', str(caught.exception))

    def test_button_fields_are_popup_only(self):
        with self.assertRaises(SourceError) as caught:
            compile_doc('Button1:\n  return \'确定\'\n')
        self.assertIn('Button1: 只用于 popup 表单', str(caught.exception))


class RefTests(unittest.TestCase):
    def test_long_form_index_counts_only_buttons(self):
        doc = (
            'Label:\n  Text:\n    return \'说明\'\n'
            'Button:\n  Text:\n    return \'a\'\n'
            'Button:\n  Text:\n    return \'b\'\n'
            'OnSubmit:\n  if {ref, bool, 1}:\n    return True\n  fi\n'
            '  return True\n'
        )
        result = compress(compile_doc(doc))
        self.assertIn('{ref, bool, 1}', result)

    def test_long_form_index_out_of_range(self):
        doc = ('Button:\n  Text:\n    return \'a\'\n'
               'OnSubmit:\n  x = {ref, bool, 1}\n  return True\n')
        with self.assertRaises(SourceError) as caught:
            compile_doc(doc)
        self.assertIn('索引越界（本表单共 1 个按钮）', str(caught.exception))
        self.assertIn('<form>(5,', str(caught.exception))

    def test_negative_ref_index_below_raw(self):
        doc = 'OnSubmit:\n  x = {ref, bool, -2}\n  return True\n'
        with self.assertRaises(SourceError) as caught:
            compile_doc(doc)
        self.assertIn('不能小于 -1', str(caught.exception))

    def test_modal_index_uses_element_order(self):
        doc = ('Input:\n  Text:\n    return \'i\'\nDivider:\n'
               'OnSubmit:\n  x = {ref, str, 1}\n  return True\n')
        with self.assertRaises(SourceError) as caught:
            compile_doc(doc, FormKind.MODAL)
        self.assertIn('元素 1 是 divider，没有取值', str(caught.exception))

    def test_modal_type_mismatch(self):
        doc = ('Input:\n  Text:\n    return \'i\'\n'
               'OnSubmit:\n  x = {ref, bool, 0}\n  return True\n')
        with self.assertRaises(SourceError) as caught:
            compile_doc(doc, FormKind.MODAL)
        self.assertIn('的值类型应为 str', str(caught.exception))

    def test_popup_raw_bool(self):
        doc = ('Button1:\n  return \'ok\'\n'
               'Button2:\n  return \'no\'\n'
               'OnSubmit:\n  ok = {ref, bool, -1}\n  return True\n')
        result = compress(compile_doc(doc, FormKind.POPUP))
        self.assertIn('{ref, bool, -1}', result)

    def test_popup_raw_type_is_bool(self):
        doc = ('Button1:\n  return \'ok\'\n'
               'Button2:\n  return \'no\'\n'
               'OnSubmit:\n  ok = {ref, int, -1}\n  return True\n')
        with self.assertRaises(SourceError) as caught:
            compile_doc(doc, FormKind.POPUP)
        self.assertIn('的值类型应为 bool', str(caught.exception))

    def test_cancel_refs(self):
        compile_doc('OnCancel:\n  reason = {ref, int, -1}\n  return True\n')
        compile_doc('OnCancel:\n  busy = {ref, bool, 1}\n  return True\n')
        with self.assertRaises(SourceError) as caught:
            compile_doc('OnCancel:\n  x = {ref, bool, 3}\n  return True\n')
        self.assertIn('取消回调只有 0/1/2', str(caught.exception))

    def test_ref_inside_string_is_ignored(self):
        doc = ('OnSubmit:\n  cmd = \'{ref, str, 99}\'\n  return True\n')
        self.assertIn('{ref, str, 99}', compile_doc(doc))

    def test_incomplete_ref_is_reported(self):
        doc = 'OnSubmit:\n  x = {ref, str}\n  return True\n'
        with self.assertRaises(SourceError) as caught:
            compile_doc(doc)
        self.assertIn('ref 要写成完整写法', str(caught.exception))

    def test_return_not_allowed_in_element_onsubmit(self):
        doc = ('Input:\n  Text:\n    return \'i\'\n'
               '  OnSubmit:\n    return True\n')
        with self.assertRaises(SourceError) as caught:
            compile_doc(doc, FormKind.MODAL)
        self.assertIn('元素级 OnSubmit 不能使用 return', str(caught.exception))

    def test_return_not_allowed_in_onselect(self):
        doc = ('Button:\n  Text:\n    return \'a\'\n'
               '  OnSelect:\n    return True\n')
        with self.assertRaises(SourceError) as caught:
            compile_doc(doc)
        self.assertIn('OnSelect: 不能使用 return', str(caught.exception))

    def test_modal_element_onsubmit_gets_arg_ref(self):
        doc = (
            'Label:\n  Text:\n    return \'说明\'\n'
            'Input:\n  Text:\n    return \'i\'\n'
            '  OnSubmit:\n    name = arg\n'
            'Divider:\n'
            'Toggle:\n  Text:\n    return \'t\'\n'
            '  OnSubmit:\n    flag = arg\n'
            'OnSubmit:\n  return True\n'
        )
        result = compress(compile_doc(doc, FormKind.MODAL))
        self.assertIn(
            'arg = {ref, str, 1} | name = arg | '
            'arg = {ref, bool, 3} | flag = arg',
            result,
        )


if __name__ == '__main__':
    unittest.main()
