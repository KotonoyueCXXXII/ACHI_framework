"""API 目录与类型表达式解析。"""

from __future__ import annotations

import unittest

from achi.api import load_catalog
from achi.lang.types import (
    ANY,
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
        self.assertTrue(compatible(parse_type('Raw'), PTR))
        self.assertTrue(compatible(parse_type('Raw'), parse_type('Ptr[Map]')))

    def test_base_types_are_strict(self):
        self.assertTrue(definitely_incompatible(INT, STR))
        self.assertFalse(compatible(INT, FLOAT))

    def test_raw_accepts_ptr_but_typed_params_stay_strict(self):
        self.assertTrue(compatible(FLOAT, INT))
        self.assertTrue(compatible(RAW, PTR))
        self.assertTrue(compatible(RAW, parse_type('Ptr[Map]')))
        self.assertFalse(compatible(INT, PTR))
        self.assertFalse(compatible(PTR, INT))
        self.assertFalse(compatible(parse_type('Ptr[Map]'), RAW))
        self.assertTrue(definitely_incompatible(INT, PTR))
        self.assertTrue(definitely_incompatible(PTR, INT))
        self.assertTrue(definitely_incompatible(STR, PTR))
        self.assertTrue(definitely_incompatible(PTR, STR))

    def test_raw_ptr_union_accepts_raw_and_ptr(self):
        raw_or_ptr = parse_type('Raw / Ptr')
        self.assertTrue(compatible(raw_or_ptr, RAW))
        self.assertTrue(compatible(raw_or_ptr, INT))
        self.assertTrue(compatible(raw_or_ptr, STR))
        self.assertTrue(compatible(raw_or_ptr, PTR))
        self.assertTrue(compatible(raw_or_ptr, parse_type('Ptr[Map]')))
        self.assertTrue(compatible(raw_or_ptr, parse_type('Ptr[None]')))
        self.assertTrue(compatible(raw_or_ptr, raw_or_ptr))

        self.assertFalse(compatible(raw_or_ptr, NONE))
        self.assertTrue(compatible(RAW, raw_or_ptr))
        self.assertTrue(compatible(PTR, raw_or_ptr))
        self.assertFalse(compatible(INT, raw_or_ptr))
        self.assertFalse(compatible(STR, raw_or_ptr))

        self.assertFalse(definitely_incompatible(RAW, PTR))
        self.assertFalse(definitely_incompatible(PTR, RAW))
        self.assertFalse(definitely_incompatible(RAW, parse_type('Ptr[None]')))
        self.assertFalse(definitely_incompatible(NONE, raw_or_ptr))
        self.assertFalse(definitely_incompatible(raw_or_ptr, NONE))
        self.assertFalse(definitely_incompatible(INT, raw_or_ptr))
        self.assertFalse(definitely_incompatible(RAW, raw_or_ptr))

    def test_any_absorbs_everything(self):
        self.assertTrue(compatible(ANY, INT))
        self.assertTrue(compatible(INT, ANY))


if __name__ == '__main__':
    unittest.main()
