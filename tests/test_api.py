"""API 目录与类型表达式解析。"""

from __future__ import annotations

import unittest

from achi.api import load_catalog
from achi.lang.types import (
    ANY,
    DIRTY_RAW,
    FLOAT,
    INT,
    NONE,
    PTR,
    RAW,
    STR,
    compatible,
    definitely_incompatible,
    parse_type,
)
from tests.support import ROOT


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(ROOT / 'LANGUAGE')

    def test_documents_are_fully_parseable(self):
        self.assertGreater(len(self.catalog.functions), 700)
        self.assertEqual(self.catalog.skipped, ())

    def test_alias_call_is_registered(self):
        signature = self.catalog.lookup(None, 'gofn')
        self.assertIsNotNone(signature)
        self.assertTrue(signature.variadic)
        self.assertEqual(signature.returns.name, 'Bool')

    def test_optional_and_variadic_params(self):
        signature = self.catalog.lookup('maps', 'new')
        self.assertEqual(signature.required_count, 0)
        self.assertTrue(signature.variadic)

    def test_unknown_function(self):
        self.assertIsNone(self.catalog.lookup('maps', 'does_not_exist'))


class TypeTests(unittest.TestCase):
    def test_parse_container(self):
        value = parse_type('Ptr[Map[Str, Any]]')
        self.assertEqual(str(value), 'Ptr[Map[Str, Any]]')

    def test_parse_union(self):
        value = parse_type('Int / Float')
        self.assertEqual(value.name, 'union')
        self.assertTrue(compatible(value, INT))
        self.assertTrue(compatible(value, FLOAT))

    def test_parse_nested_tuple(self):
        value = parse_type('Ptr[Slice[Tuple[Int, Str]]]')
        self.assertEqual(str(value), 'Ptr[Slice[Tuple[Int, Str]]]')

    def test_legacy_lowercase_aliases_are_normalized(self):
        self.assertEqual(
            str(parse_type('Ptr[Map[str, int]]')), 'Ptr[Map[Str, Int]]')

    def test_alias_is_permissive(self):
        alias = parse_type('Ptr[Pos]')
        self.assertFalse(definitely_incompatible(alias, parse_type('Ptr[Tuple[Int, Int]]')))

    def test_raw_accepts_base_types(self):
        self.assertTrue(compatible(parse_type('Raw'), STR))

    def test_base_types_are_strict(self):
        self.assertTrue(definitely_incompatible(INT, STR))
        self.assertFalse(compatible(INT, FLOAT))

    def test_numeric_and_handle_widening(self):
        self.assertTrue(compatible(FLOAT, INT))
        self.assertFalse(compatible(INT, PTR))
        self.assertTrue(definitely_incompatible(INT, PTR))
        self.assertTrue(definitely_incompatible(PTR, INT))

    def test_dirty_raw_accepts_raw_and_ptr(self):
        self.assertTrue(compatible(DIRTY_RAW, RAW))
        self.assertTrue(compatible(DIRTY_RAW, INT))
        self.assertTrue(compatible(DIRTY_RAW, STR))
        self.assertTrue(compatible(DIRTY_RAW, PTR))
        self.assertTrue(compatible(DIRTY_RAW, parse_type('Ptr[Map]')))
        self.assertTrue(compatible(DIRTY_RAW, parse_type('Ptr[None]')))
        self.assertTrue(compatible(DIRTY_RAW, DIRTY_RAW))

        self.assertFalse(compatible(DIRTY_RAW, NONE))
        self.assertFalse(compatible(RAW, DIRTY_RAW))
        self.assertFalse(compatible(PTR, DIRTY_RAW))
        self.assertFalse(compatible(INT, DIRTY_RAW))
        self.assertFalse(compatible(STR, DIRTY_RAW))

        self.assertTrue(definitely_incompatible(RAW, PTR))
        self.assertTrue(definitely_incompatible(PTR, RAW))
        self.assertTrue(definitely_incompatible(RAW, parse_type('Ptr[None]')))
        self.assertFalse(definitely_incompatible(NONE, DIRTY_RAW))
        self.assertFalse(definitely_incompatible(DIRTY_RAW, NONE))
        self.assertFalse(definitely_incompatible(INT, DIRTY_RAW))
        self.assertFalse(definitely_incompatible(RAW, DIRTY_RAW))

    def test_any_absorbs_everything(self):
        self.assertTrue(compatible(ANY, INT))
        self.assertTrue(compatible(INT, ANY))


if __name__ == '__main__':
    unittest.main()
