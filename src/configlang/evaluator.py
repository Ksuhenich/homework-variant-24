"""Вычисление дерева Lark без eval, exec и исполнения входного Python."""

import operator
from dataclasses import dataclass
from decimal import Decimal, localcontext

from .parser import parse

BINARY_ARITY = 2
DECIMAL_PRECISION = 28
BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}


@dataclass(frozen=True)
class Operation:
    """Оператор постфиксного выражения, отличный от строкового значения."""

    symbol: str


def numeric(value):
    """Проверить числовой тип без неявного преобразования строк."""
    if not isinstance(value, (int, Decimal)):
        raise ValueError("арифметическая операция требует числа")
    return value


def arithmetic(symbol, left, right):
    """Посчитать бинарную операцию в исходном порядке операндов."""
    numeric(left)
    numeric(right)
    if symbol != "/":
        return BINARY[symbol](left, right)
    if right == 0:
        raise ValueError("деление на ноль")
    return Decimal(left) / Decimal(right)


def sorted_array(value):
    """Вернуть отсортированную копию однородного массива скаляров."""
    if not isinstance(value, list):
        raise ValueError("sort() требует массив")
    if not value:
        return []
    numbers = all(isinstance(item, (int, Decimal)) for item in value)
    strings = all(isinstance(item, str) for item in value)
    if not (numbers or strings):
        raise ValueError("sort(): нужны только числа или только строки")
    return sorted(value)


def apply_operation(stack, symbol):
    """Снять требуемое число операндов и положить один результат."""
    arity = 1 if symbol == "sort()" else BINARY_ARITY
    if len(stack) < arity:
        raise ValueError(f"недостаточно операндов для {symbol}")
    if symbol == "sort()":
        stack.append(sorted_array(stack.pop()))
        return
    right = stack.pop()
    left = stack.pop()
    stack.append(arithmetic(symbol, left, right))


class Evaluator:
    """Вычислять определения слева направо с отдельным окружением."""

    def __init__(self):
        """Начать с пустого словаря констант."""
        self.constants = {}

    def evaluate(self, tree):
        """Обработать узел дерева и дополнить ошибку его позицией."""
        try:
            return getattr(self, str(tree.data))(tree.children)
        except ValueError as error:
            raise ValueError(f"строка {tree.meta.line}: {error}") from error

    def start(self, children):
        """Сохранить порядок объявлений и обычных значений документа."""
        entries = []
        for child in children:
            value = self.evaluate(child)
            name = None
            if child.data == "definition":
                name = str(child.children[0])
            entries.append((name, value))
        return entries

    def definition(self, children):
        """Вычислить значение до объявления новой неизменяемой константы."""
        name, node = children
        name = str(name)
        if name in self.constants:
            raise ValueError(f"константа уже объявлена: {name}")
        value = self.evaluate(node)
        self.constants[name] = value
        return value

    def number(self, children):
        """Преобразовать HEX в целое произвольной точности."""
        return int(children[0], 16)

    def decimal(self, children):
        """Прочитать десятичный операнд внутри выражения."""
        return int(children[0], 10)

    def string(self, children):
        """Снять только ограничители [[ и ]], сохранив пробелы."""
        return str(children[0])[2:-2]

    def array(self, children):
        """Вычислить все вложенные значения массива."""
        return [self.evaluate(child) for child in children]

    def reference(self, children):
        """Разрешить только ранее объявленные имена."""
        name = str(children[0])
        if name not in self.constants:
            raise ValueError(f"неизвестная константа: {name}")
        return self.constants[name]

    def operation(self, children):
        """Создать оператор арифметики из токена Lark."""
        return Operation(str(children[0]))

    def sort_operation(self, children):
        """Создать унарную операцию сортировки."""
        return Operation("sort()")

    def expression(self, children):
        """Вычислить постфиксное выражение с проверкой остатка стека."""
        stack = []
        for child in children:
            value = self.evaluate(child)
            if isinstance(value, Operation):
                apply_operation(stack, value.symbol)
            else:
                stack.append(value)
        if len(stack) != 1:
            raise ValueError("выражение должно оставлять ровно одно значение")
        return stack[0]


def evaluate(source):
    """Разобрать и вычислить независимый документ в контексте Decimal."""
    with localcontext() as context:
        context.prec = DECIMAL_PRECISION
        return Evaluator().evaluate(parse(source))
