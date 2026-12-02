"""Проверки констант, всех операций, вложенности и семантических ошибок."""

import unittest
from decimal import Decimal

from configlang.evaluator import evaluate


class EvaluatorTests(unittest.TestCase):
    """Тестировать значения независимо от XML-сериализации."""

    def test_constants_and_order(self):
        """Константы доступны последующим определениям и выражениям."""
        result = evaluate("def A := 0xA; def B := ${A 1 +}; ${B A -}")
        self.assertEqual(result, [("A", 10), ("B", 11), (None, 1)])

    def test_arithmetic(self):
        """Все четыре операции, порядок вычитания и дробное деление."""
        result = evaluate("${0x9 0x2 +} ${0x9 0x2 -} ${0x9 0x2 *} "
                          "${0x9 0x2 /} ${0x1 0x2 -}")
        self.assertEqual([v for _, v in result],
                         [11, 7, 18, Decimal("4.5"), -1])

    def test_nested_values_and_expressions(self):
        """Массивы содержат строки, массивы и вложенные выражения."""
        result = evaluate("array([[a]], array(0x1, ${${0x2 1 +} 2 *}))")
        self.assertEqual(result, [(None, ["a", [1, 6]])])

    def test_sort_does_not_mutate_constant(self):
        """sort() возвращает копию, не изменяя объявленный массив."""
        result = evaluate("def A := array(0x3,0x1,0x2); ${A sort()} ${A}")
        self.assertEqual(result, [("A", [3, 1, 2]),
                                  (None, [1, 2, 3]), (None, [3, 1, 2])])

    def test_sort_strings_and_empty(self):
        """Однородные строки и пустой массив можно сортировать."""
        result = evaluate("${array([[z]],[[a]]) sort()} ${array() sort()}")
        self.assertEqual(result, [(None, ["a", "z"]), (None, [])])

    def test_semantic_errors(self):
        """Неизвестные/повторные имена, типы и неверный стек отклоняются."""
        cases = ["${A}", "def A := 0x1; def A := 0x2;", "${0x1 +}",
                 "${0x1 0x2}", "${0x1 0x0 /}", "${[[a]] 0x1 +}",
                 "${0x1 sort()}", "${array([[a]],0x1) sort()}",
                 "${array(array()) sort()}", "def A := ${A};"]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ValueError, "строка"):
                    evaluate(source)

    def test_independent_documents(self):
        """Имена не сохраняются между запусками трансляции."""
        evaluate("def A := 0x1;")
        with self.assertRaises(ValueError):
            evaluate("${A}")
