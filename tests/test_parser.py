"""Tests for the parser."""

import unittest
from pathlib import Path

from kinema import ast
from kinema.ast import format_expr, format_tree
from kinema.errors import KinemaSyntaxError
from kinema.parser import parse

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def expr(source):
    """Parse `let x = <source>` and return the expression, formatted."""
    return format_expr(parse(f"let x = {source}").body[0].value)


class TestExpressions(unittest.TestCase):
    def test_multiplication_before_addition(self):
        self.assertEqual(expr("2 + 3 * 4"), "(2 + (3 * 4))")

    def test_brackets_override_precedence(self):
        self.assertEqual(expr("(2 + 3) * 4"), "((2 + 3) * 4)")

    def test_operators_group_left_to_right(self):
        self.assertEqual(expr("10 - 4 - 3"), "((10 - 4) - 3)")

    def test_negative_numbers(self):
        self.assertEqual(expr("-100"), "(-100)")

    def test_comparison_and_logic(self):
        self.assertEqual(expr("a < 5 and not b or c"), "(((a < 5) and (not b)) or c)")

    def test_function_call(self):
        self.assertEqual(expr("reach(200, 150)"), "reach(200, 150)")


class TestStatements(unittest.TestCase):
    def test_command_forms(self):
        program = parse('home\nspeed 50\ngrip close\nmove_to(120, 80)\nsay "hi"')
        commands = [(c.name, [format_expr(a) for a in c.args]) for c in program.body]
        self.assertEqual(commands, [
            ("home", []),
            ("speed", ["50"]),
            ("grip", ["close"]),
            ("move_to", ["120", "80"]),
            ("say", ['"hi"']),
        ])

    def test_let_and_assign(self):
        let, assign = parse("let x = 5\nx = x + 1").body
        self.assertIsInstance(let, ast.Let)
        self.assertIsInstance(assign, ast.Assign)
        self.assertEqual(format_expr(assign.value), "(x + 1)")

    def test_repeat_block(self):
        node = parse("repeat 3 {\n  home\n  grip open\n}").body[0]
        self.assertIsInstance(node, ast.Repeat)
        self.assertEqual(len(node.body), 2)

    def test_if_else_on_same_line(self):
        node = parse("if x > 1 {\n home\n} else {\n grip open\n}").body[0]
        self.assertEqual((len(node.then_body), len(node.else_body)), (1, 1))

    def test_else_on_next_line(self):
        node = parse("if x > 1 {\n home\n}\nelse {\n grip open\n}").body[0]
        self.assertEqual(len(node.else_body), 1)

    def test_else_if_chain(self):
        node = parse("if x == 1 {\n home\n} else if x == 2 {\n grip open\n} else {\n say \"other\"\n}").body[0]
        self.assertIsInstance(node.else_body[0], ast.If)
        self.assertEqual(len(node.else_body[0].else_body), 1)

    def test_nested_blocks(self):
        tree = format_tree(parse("repeat 2 {\n  while x < 3 {\n    x = x + 1\n  }\n}"))
        self.assertEqual(tree, "Program\n  Repeat 2 times\n    While (x < 3)\n      Assign x = (x + 1)")


class TestErrors(unittest.TestCase):
    def assertSyntaxError(self, source, message, line):
        with self.assertRaises(KinemaSyntaxError) as caught:
            parse(source)
        self.assertIn(message, str(caught.exception))
        self.assertEqual(caught.exception.line, line)

    def test_missing_closing_brace(self):
        self.assertSyntaxError("home\nrepeat 3 {\n  home\n", "missing its closing '}'", 2)

    def test_missing_opening_brace(self):
        self.assertSyntaxError("repeat 3\n  home\n", "expected '{' to start the repeat block", 1)

    def test_unclosed_bracket(self):
        self.assertSyntaxError("move_to(120, 80", "expected ')' to close the brackets after 'move_to'", 1)

    def test_missing_value(self):
        self.assertSyntaxError("let x = ", "expected a value", 1)

    def test_stray_closing_brace(self):
        self.assertSyntaxError("home\n}", "without a matching '{'", 2)

    def test_two_instructions_on_one_line(self):
        self.assertSyntaxError("move_to(1, 2) home", "expected a new line", 1)


class TestExamples(unittest.TestCase):
    def test_example_programs_parse(self):
        for program in EXAMPLES.glob("*.arm"):
            if program.name == "typo.arm":
                continue
            with self.subTest(program=program.name):
                self.assertIsInstance(parse(program.read_text()), ast.Program)


if __name__ == "__main__":
    unittest.main()
