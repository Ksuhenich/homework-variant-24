"""Полный CLI: stdin UTF-8 -> вычисление -> файл XML."""

import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as element_tree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(source, *arguments):
    """Выполнить транслятор с реальным двоичным стандартным вводом."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get(
        "PYTHONPATH", "")
    return subprocess.run([sys.executable, "-m", "configlang", *arguments],
                          input=source, cwd=ROOT, env=env,
                          capture_output=True, timeout=10)


class CliTests(unittest.TestCase):
    """Проверить два предметных примера и сохранность файла при ошибках."""

    def test_domain_examples(self):
        """Записать и прочитать реальные XML двух конфигураций."""
        cases = [("web.conf", "array/number", ["8080", "4", "12"]),
                 ("sensors.conf", "array/array/number",
                  ["20", "25", "30", "10", "0.25"])]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "result.xml"
            for name, selector, expected in cases:
                result = run_cli((ROOT / "examples" / name).read_bytes(),
                                 "-o", str(path))
                self.assertEqual(result.returncode, 0, result.stderr)
                root = element_tree.parse(path).getroot()
                self.assertEqual([node.text for node in root.findall(selector)],
                                 expected)
                self.assertFalse(root.findall(".//constant"))
                self.assertEqual([node.tag for node in root], ["array"])
                self.assertFalse(result.stdout)

    def test_errors_preserve_existing_output(self):
        """Синтаксис, семантика и невалидный UTF-8 не затирают файл."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "existing.xml"
            path.write_bytes(b"unchanged")
            for source in (b"array(", b"${MISSING}", b"\xff",
                           b"${0x1 0x0 /}"):
                result = run_cli(source, "--output", str(path))
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(result.stderr)
                self.assertEqual(path.read_bytes(), b"unchanged")

    def test_missing_output_and_directory(self):
        """Параметр обязателен, каталог не принимается за выходной файл."""
        self.assertNotEqual(run_cli(b"0x1").returncode, 0)
        with tempfile.TemporaryDirectory() as folder:
            result = run_cli(b"0x1", "-o", folder)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(list(Path(folder).iterdir()))

    def test_nested_output_parent(self):
        """Создать отсутствующий каталог и обработать BOM."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "new" / "output.xml"
            result = run_cli(b"\xef\xbb\xbf0xA", "-o", str(path))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(element_tree.parse(path).getroot()[0].text, "10")
