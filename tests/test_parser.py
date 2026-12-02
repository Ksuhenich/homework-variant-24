"""Синтаксис варианта 24, вложенность и позиции ошибок."""

import unittest

from configlang.parser import parse


class ParserTests(unittest.TestCase):
    """Проверить грамматику Lark независимо от вычислений."""

    def test_all_constructs(self):
        """Числа, строки, массивы, объявления и выражения распознаются."""
        source = ("* Comment\ndef A := 0xFF;\n"
                  "array([[строка]], array(0X0, ${A 1 +}), array())")
        self.assertEqual(parse(source).data, "start")

    def test_empty_and_bom(self):
        """Пустой документ и BOM допустимы."""
        self.assertFalse(parse("\ufeff\n* comment\n").children)

    def test_invalid_syntax(self):
        """Неверные числа, имена, разделители и незакрытые блоки - ошибки."""
        cases = ["42", "0x", "0xG", "def a := 0x1;", "def A1 := 0x1;",
                 "def A := 0x1", "array(0x1,)", "[[unclosed", "${}",
                 "array(0x1 0x2)", "${A @}", "${A unknown()}"]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ValueError, "строка"):
                    parse(source)

    def test_comment_does_not_eat_string_or_multiply(self):
        """Звездочка в строке и постфиксное умножение сохраняются."""
        tree = parse("[[* text\n* inside]]\n${0x2 0x3 *}\n")
        self.assertEqual(len(tree.children), 2)
