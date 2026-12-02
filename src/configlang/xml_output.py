"""Типизированный XML с экранированием и проверкой допустимых символов."""

import re
import xml.etree.ElementTree as ET
from decimal import Decimal

from .evaluator import evaluate

INVALID_XML = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]"
)


def append_value(parent, value):
    """Добавить значение, рекурсивно сохранив тип и вложенность массива."""
    if isinstance(value, list):
        node = ET.SubElement(parent, "array")
        for item in value:
            append_value(node, item)
    elif isinstance(value, str):
        if INVALID_XML.search(value):
            raise ValueError("строка содержит недопустимый символ XML 1.0")
        ET.SubElement(parent, "string").text = value
    else:
        if isinstance(value, Decimal) and not value.is_finite():
            raise ValueError("результат не является конечным числом")
        node = ET.SubElement(parent, "number")
        node.text = str(value)


def serialize(entries):
    """Сохранить порядок элементов и имена объявленных констант."""
    root = ET.Element("configuration")
    for name, value in entries:
        if name is None:
            append_value(root, value)
        else:
            node = ET.SubElement(root, "constant", name=name)
            append_value(node, value)
    ET.indent(root, space="  ")
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return data.replace(b"\r", b"&#13;")


def convert(source):
    """Полностью разобрать и вычислить документ до формирования XML."""
    return serialize(evaluate(source))
