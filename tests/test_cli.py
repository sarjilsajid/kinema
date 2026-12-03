"""Tests for the command-line entry point.

Run all tests with:
    python3 -m unittest
"""

import unittest
from pathlib import Path

from kinema.__main__ import main

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


class TestCli(unittest.TestCase):
    def test_runs_hello_example(self):
        self.assertEqual(main([str(EXAMPLES / "hello.arm")]), 0)

    def test_rejects_wrong_file_type(self):
        self.assertEqual(main(["program.txt"]), 1)

    def test_reports_missing_file(self):
        self.assertEqual(main(["does_not_exist.arm"]), 1)


if __name__ == "__main__":
    unittest.main()
