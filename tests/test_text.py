"""文本扫描、注释、转义与压缩。"""

from __future__ import annotations

import unittest

from achi.errors import SourceError
from achi.text import (
    compress,
    escape_command,
    escape_hpl_string,
    escape_multiline_strings,
    has_return_statement,
    mask_comments,
    mask_strings,
    quote_command,
    strip_comments,
    unescape_command,
)


class EscapeTests(unittest.TestCase):
    def test_backslash_before_quote(self):
        self.assertEqual(escape_command('a\\b"c'), 'a\\\\b\\"c')

    def test_plain_text_unchanged(self):
        self.assertEqual(escape_command('§a你好'), '§a你好')

    def test_quote_command_and_unescape_round_trip(self):
        text = 'a\\b"c'
        quoted = quote_command(text)
        self.assertEqual(quoted, '"a\\\\b\\"c"')
        self.assertEqual(unescape_command(quoted[1:-1]), text)

    def test_hpl_string_escape(self):
        self.assertEqual(escape_hpl_string("a'b\\c"), "a\\'b\\\\c")


class MultilineStringTests(unittest.TestCase):
    def test_newlines_inside_literal_become_escapes(self):
        text = "msg = '第一行\n    第二行'\nreturn msg"
        self.assertEqual(
            escape_multiline_strings(text),
            "msg = '第一行\\n    第二行'\nreturn msg",
        )

    def test_existing_escapes_and_code_newlines_are_kept(self):
        text = "x = 'a\\nb'\ny = 'c\nd'"
        self.assertEqual(
            escape_multiline_strings(text),
            "x = 'a\\nb'\ny = 'c\\nd'",
        )


class CompressTests(unittest.TestCase):
    def test_blank_lines_removed(self):
        self.assertEqual(compress('a\n\nb\n'), 'a\nb')

    def test_quoted_multiline_joined_with_pipe(self):
        text = 'customform onsubmit "f" "line1\nline2"'
        self.assertEqual(
            compress(text), 'customform onsubmit "f" "line1 | line2"')

    def test_line_comment_inside_body_dropped(self):
        text = 'cmd "a\n// note\nb"'
        self.assertEqual(compress(text), 'cmd "a | b"')

    def test_escaped_quotes_do_not_end_argument(self):
        text = 'cmd "say \\"hi\\"\nnext"'
        self.assertEqual(compress(text), 'cmd "say \\"hi\\" | next"')


class StripCommentTests(unittest.TestCase):
    def test_line_comment_keeps_newline(self):
        self.assertEqual(strip_comments("a = 1 // x\nb = 2"), "a = 1 \nb = 2")

    def test_block_comment_keeps_line_count(self):
        source = 'a = 1 /* one\ntwo */ + 2'
        result = strip_comments(source)
        self.assertEqual(result, 'a = 1 \n + 2')
        self.assertEqual(source.count('\n'), result.count('\n'))

    def test_comment_markers_inside_strings_are_kept(self):
        source = "url = 'http://x/*y*/' // tail"
        self.assertEqual(strip_comments(source), "url = 'http://x/*y*/' ")

    def test_unterminated_block_comment_reports_line(self):
        with self.assertRaises(SourceError) as caught:
            strip_comments('a = 1\n/* never closes', 'x.hpl')
        self.assertIn('块注释', str(caught.exception))
        self.assertIn('x.hpl(2,1)', str(caught.exception))

    def test_unterminated_string_is_preserved(self):
        self.assertEqual(strip_comments("a = 'oops"), "a = 'oops")


class MaskTests(unittest.TestCase):
    def test_mask_strings_preserves_newlines_and_offsets(self):
        source = "a = 'x\ny' + 1"
        masked = mask_strings(source)
        self.assertEqual(len(masked), len(source))
        self.assertEqual(masked.count('\n'), source.count('\n'))
        self.assertIn('+ 1', masked)

    def test_mask_comments_preserves_code(self):
        self.assertEqual(
            mask_comments('a // b\nc'),
            'a     \nc',
        )

    def test_return_inside_string_not_detected(self):
        self.assertFalse(has_return_statement("x = 'return 1'"))
        self.assertTrue(has_return_statement('if x:\n  return True\nfi'))


if __name__ == '__main__':
    unittest.main()
