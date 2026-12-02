"""Синтаксический разбор всей программы специализированным LALR-парсером."""

from pathlib import Path

from lark import Lark, UnexpectedInput

GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark(GRAMMAR.read_text(encoding="utf-8"), parser="lalr",
              propagate_positions=True, maybe_placeholders=False)


def parse(source):
    """Вернуть дерево Lark; синтаксическая ошибка содержит строку и столбец."""
    try:
        return PARSER.parse(source.lstrip("\ufeff"))
    except UnexpectedInput as error:
        message = (f"синтаксическая ошибка, строка {error.line}, "
                   f"столбец {error.column}\n{error.get_context(source)}")
        raise ValueError(message) from error
