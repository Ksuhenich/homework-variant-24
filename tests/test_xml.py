"""Сохранность данных и типов после XML-сериализации."""

import unittest
import xml.etree.ElementTree as ET

from configlang.xml_output import convert


class XmlTests(unittest.TestCase):
    """Проверить экранирование, Unicode и рекурсивные массивы."""

    def test_types_and_names(self):
        """Имена констант и порядок значений сохраняются."""
        root = ET.fromstring(convert("def A := 0x10; array([[a]],0x0)"))
        self.assertEqual(root.tag, "configuration")
        self.assertEqual(root[0].attrib, {"name": "A"})
        self.assertEqual(root[0][0].text, "16")
        self.assertEqual([x.tag for x in root[1]], ["string", "number"])

    def test_escaping_and_whitespace(self):
        """XML-метасимволы, переводы строк и пробелы не теряются."""
        text = '  <Привет> & "world"\n* not a comment  '
        root = ET.fromstring(convert("[[" + text + "]]"))
        self.assertEqual(root[0].text, text)

    def test_nested_and_empty(self):
        """Пустые структуры имеют правильный тип XML."""
        root = ET.fromstring(convert("array(array(),[[]],array(0x1))"))
        self.assertEqual(root[0][0].tag, "array")
        self.assertFalse(list(root[0][0]))
        self.assertEqual(root[0][1].tag, "string")
        self.assertEqual(root[0][2][0].text, "1")
        self.assertEqual(len(ET.fromstring(convert(""))), 0)

    def test_invalid_xml_character(self):
        """Не выдавать невалидный XML для запрещенных управляющих символов."""
        with self.assertRaises(ValueError):
            convert("[[a\x00b]]")

    def test_fractional_number(self):
        """Дробный результат деления записывается числом, не строкой."""
        root = ET.fromstring(convert("${0x1 0x4 /}"))
        self.assertEqual((root[0].tag, root[0].text), ("number", "0.25"))
