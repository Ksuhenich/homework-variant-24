"""Сохранность данных и типов после XML-сериализации."""

import unittest
import xml.etree.ElementTree as element_tree

from configlang.xml_output import convert


class XmlTests(unittest.TestCase):
    """Проверить экранирование, Unicode и рекурсивные массивы."""

    def test_constants_are_compile_time_only(self):
        """Объявление не выводится, но его значение доступно выражению."""
        source = "def A := 0x10; array([[a]],${A})"
        root = element_tree.fromstring(convert(source))
        self.assertEqual(root.tag, "configuration")
        self.assertEqual([x.tag for x in root], ["array"])
        self.assertEqual([x.tag for x in root[0]], ["string", "number"])
        self.assertEqual(root[0][1].text, "16")
        self.assertFalse(root.findall(".//constant"))

    def test_definitions_only_produce_empty_document(self):
        """Неиспользованные константы не создают выходных значений."""
        root = element_tree.fromstring(convert("def HOST := [[localhost]];"))
        self.assertFalse(list(root))

    def test_values_keep_order_around_definitions(self):
        """Промежуточные объявления не меняют порядок итоговых значений."""
        source = "0x1 def A := 0x2; ${A} def B := ${A 1 +}; array(${B})"
        root = element_tree.fromstring(convert(source))
        self.assertEqual([x.tag for x in root], ["number", "number", "array"])
        self.assertEqual([root[0].text, root[1].text, root[2][0].text],
                         ["1", "2", "3"])
        self.assertFalse(root.findall(".//constant"))

    def test_escaping_and_whitespace(self):
        """XML-метасимволы, переводы строк и пробелы не теряются."""
        text = '  <Привет> & "world"\n* not a comment  '
        root = element_tree.fromstring(convert("[[" + text + "]]"))
        self.assertEqual(root[0].text, text)

    def test_nested_and_empty(self):
        """Пустые структуры имеют правильный тип XML."""
        source = "array(array(),[[]],array(0x1))"
        root = element_tree.fromstring(convert(source))
        self.assertEqual(root[0][0].tag, "array")
        self.assertFalse(list(root[0][0]))
        self.assertEqual(root[0][1].tag, "string")
        self.assertEqual(root[0][2][0].text, "1")
        self.assertEqual(len(element_tree.fromstring(convert(""))), 0)

    def test_invalid_xml_character(self):
        """Не выдавать невалидный XML для запрещенных управляющих символов."""
        with self.assertRaises(ValueError):
            convert("[[a\x00b]]")

    def test_fractional_number(self):
        """Дробный результат деления записывается числом, не строкой."""
        root = element_tree.fromstring(convert("${0x1 0x4 /}"))
        self.assertEqual((root[0].tag, root[0].text), ("number", "0.25"))
