"""Перевод учебного языка из stdin в XML-файл, вариант 24."""

import argparse
import os
import sys
import tempfile
from decimal import DecimalException
from pathlib import Path

from .xml_output import convert


def save_atomic(path, data):
    """Заменить файл только после успешной записи полного результата."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            temporary = Path(out.name)
            out.write(data)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def main(argv=None):
    """Прочитать UTF-8 из stdin; при ошибке не изменять выходной файл."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", "-o", type=Path, required=True)
    args = cli.parse_args(argv)
    try:
        source = sys.stdin.buffer.read().decode("utf-8-sig")
        data = convert(source)
        save_atomic(args.output, data)
    except (OSError, UnicodeError, ValueError, RecursionError,
            DecimalException) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
