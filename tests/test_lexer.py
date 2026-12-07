"""Tests for the lexer."""

import unittest

from kinema.errors import KinemaSyntaxError
from kinema.lexer import TokenType as T
from kinema.lexer import tokenize


def types(source):
    return [token.type for token in tokenize(source)]


class TestLexer(unittest.TestCase):
    def test_command_with_arguments(self):
        self.assertEqual(
            types("move_to(120, 80)"),
            [T.IDENT, T.LPAREN, T.NUMBER, T.COMMA, T.NUMBER, T.RPAREN, T.NEWLINE, T.EOF],
        )

    def test_number_values(self):
        tokens = tokenize("12 3.5 .25")
        self.assertEqual([t.value for t in tokens[:3]], [12, 3.5, 0.25])

    def test_keywords_are_recognised(self):
        self.assertEqual(
            types("let repeat while if else and or not true false")[:10],
            [T.LET, T.REPEAT, T.WHILE, T.IF, T.ELSE, T.AND, T.OR, T.NOT, T.TRUE, T.FALSE],
        )

    def test_names_that_are_not_keywords(self):
        tokens = tokenize("home grip speed")
        self.assertEqual([t.value for t in tokens[:3]], ["home", "grip", "speed"])
        self.assertTrue(all(t.type is T.IDENT for t in tokens[:3]))

    def test_string(self):
        token = tokenize('say "Target out of reach!"')[1]
        self.assertEqual((token.type, token.value), (T.STRING, "Target out of reach!"))

    def test_two_character_operators(self):
        self.assertEqual(
            types("a == b != c <= d >= e < f > g = h")[1:-2:2],
            [T.EQ, T.NOT_EQ, T.LESS_EQ, T.GREATER_EQ, T.LESS, T.GREATER, T.ASSIGN],
        )

    def test_comments_and_blank_lines_are_ignored(self):
        self.assertEqual(types("# a comment\n\n\nhome  # go home\n"), [T.IDENT, T.NEWLINE, T.EOF])

    def test_line_and_column_are_tracked(self):
        token = tokenize("home\n  move_to(1, 2)")[2]
        self.assertEqual((token.value, token.line, token.column), ("move_to", 2, 3))

    def test_unexpected_character_reports_position(self):
        with self.assertRaises(KinemaSyntaxError) as caught:
            tokenize("home\nmove_to(1, @)")
        self.assertEqual((caught.exception.line, caught.exception.column), (2, 12))
        self.assertIn("unexpected character '@'", str(caught.exception))

    def test_unclosed_string(self):
        with self.assertRaises(KinemaSyntaxError) as caught:
            tokenize('say "hello')
        self.assertIn("closing quote", str(caught.exception))

    def test_number_with_two_decimal_points(self):
        with self.assertRaises(KinemaSyntaxError):
            tokenize("1.2.3")

    def test_whole_example_program_lexes(self):
        from pathlib import Path

        examples = Path(__file__).resolve().parent.parent / "examples"
        for program in examples.glob("*.arm"):
            if program.name == "typo.arm":
                continue  # this example contains a deliberate mistake
            with self.subTest(program=program.name):
                self.assertIs(tokenize(program.read_text())[-1].type, T.EOF)


if __name__ == "__main__":
    unittest.main()
