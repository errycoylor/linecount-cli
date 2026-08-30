import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from linecount.cli import main
from linecount.counter import (
    Counts,
    UsageError,
    classify_line,
    count_file,
    count_paths,
    normalize_extensions,
    summarize,
)

PY_MARKERS = ("#",)


class ClassifyLineTest(unittest.TestCase):
    def test_blank_lines(self):
        self.assertEqual(classify_line("   \n", PY_MARKERS), "blank")

    def test_indented_comment(self):
        self.assertEqual(classify_line("    # note\n", PY_MARKERS), "comment")

    def test_code_with_trailing_comment(self):
        self.assertEqual(classify_line("x = 1  # inline\n", PY_MARKERS), "code")

    def test_shebang_is_comment(self):
        self.assertEqual(classify_line("#!/usr/bin/env python\n", PY_MARKERS), "comment")


class NormalizeExtensionsTest(unittest.TestCase):
    def test_accepts_mixed_separators_and_dots(self):
        self.assertEqual(normalize_extensions("py, .sh;go"), (".py", ".sh", ".go"))

    def test_duplicates_collapse(self):
        self.assertEqual(normalize_extensions("py,py"), (".py",))

    def test_rejects_unknown_extension(self):
        with self.assertRaises(UsageError):
            normalize_extensions("py,cobol")

    def test_rejects_empty_filter(self):
        with self.assertRaises(UsageError):
            normalize_extensions(" , ")


class CountTreeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "src").mkdir()
        (self.root / "src" / "app.py").write_text("# head\n\nvalue = 1\n", encoding="utf-8")
        (self.root / "src" / "run.sh").write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
        (self.root / "notes.md").write_text("text\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_counts_single_file(self):
        counts = count_file(self.root / "src" / "app.py", PY_MARKERS)
        self.assertEqual(counts, Counts(code=1, comment=1, blank=1))

    def test_walks_tree_and_filters_extensions(self):
        results = count_paths([str(self.root)], (".py", ".sh"))
        self.assertEqual(len(results), 2)
        self.assertEqual(summarize(results).total, 5)

    def test_missing_path_raises(self):
        with self.assertRaises(FileNotFoundError):
            count_paths([str(self.root / "absent")], (".py",))


class CliTest(unittest.TestCase):
    def test_table_output_has_total_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.py").write_text("# c\nx = 1\n", encoding="utf-8")
            buffer = StringIO()
            with redirect_stdout(buffer):
                code = main([tmp, "--ext", "py"])
            self.assertEqual(code, 0)
            self.assertIn("total", buffer.getvalue())

    def test_quiet_suppresses_file_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.py").write_text("x = 1\n", encoding="utf-8")
            buffer = StringIO()
            with redirect_stdout(buffer):
                main([tmp, "--ext", "py", "--quiet"])
            self.assertEqual(len(buffer.getvalue().strip().splitlines()), 2)

    def test_json_output_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.py").write_text("x = 1\n", encoding="utf-8")
            buffer = StringIO()
            with redirect_stdout(buffer):
                main([tmp, "--ext", "py", "--json"])
            payload = json.loads(buffer.getvalue())
            self.assertEqual(payload["total"]["code"], 1)
