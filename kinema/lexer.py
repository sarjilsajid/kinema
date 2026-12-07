"""The lexer: turns Kinema source text into a list of tokens.

A token is the smallest meaningful piece of a program, like a word in a
sentence. For example, the line

    move_to(120, 80)

becomes the tokens

    IDENT 'move_to', LPAREN, NUMBER 120, COMMA, NUMBER 80, RPAREN, NEWLINE

Every token remembers its line and column so that later stages can point
the user at the exact place an error happened.
"""

from dataclasses import dataclass
from enum import Enum, auto

from kinema.errors import KinemaSyntaxError


class TokenType(Enum):
    # Values
    NUMBER = auto()
    STRING = auto()
    IDENT = auto()

    # Keywords
    LET = auto()
    REPEAT = auto()
    WHILE = auto()
    IF = auto()
    ELSE = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    TRUE = auto()
    FALSE = auto()

    # Brackets and separators
    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    COMMA = auto()

    # Operators
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    ASSIGN = auto()      # =
    EQ = auto()          # ==
    NOT_EQ = auto()      # !=
    LESS = auto()        # <
    LESS_EQ = auto()     # <=
    GREATER = auto()     # >
    GREATER_EQ = auto()  # >=

    # Structure
    NEWLINE = auto()
    EOF = auto()


KEYWORDS = {
    "let": TokenType.LET,
    "repeat": TokenType.REPEAT,
    "while": TokenType.WHILE,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
}

SINGLE_CHAR_TOKENS = {
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    ",": TokenType.COMMA,
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
}

# Two-character operators are checked before their one-character versions,
# so that "<=" is read as one token rather than "<" followed by "=".
COMPARISON_TOKENS = {
    "==": TokenType.EQ,
    "!=": TokenType.NOT_EQ,
    "<=": TokenType.LESS_EQ,
    ">=": TokenType.GREATER_EQ,
    "=": TokenType.ASSIGN,
    "<": TokenType.LESS,
    ">": TokenType.GREATER,
}


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: object
    line: int
    column: int

    def __repr__(self):
        if self.value is None:
            return f"{self.type.name}"
        return f"{self.type.name}({self.value!r})"


class Lexer:
    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens = []

    # --- reading characters ------------------------------------------------

    def _peek(self, offset=0):
        index = self.pos + offset
        return self.source[index] if index < len(self.source) else ""

    def _advance(self):
        char = self.source[self.pos]
        self.pos += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def _add(self, token_type, value, line, column):
        self.tokens.append(Token(token_type, value, line, column))

    # --- main loop -----------------------------------------------------------

    def tokenize(self):
        while self.pos < len(self.source):
            char = self._peek()
            line, column = self.line, self.column

            if char in " \t\r":
                self._advance()
            elif char == "#":
                self._skip_comment()
            elif char == "\n":
                self._advance()
                self._add_newline(line, column)
            elif char.isdigit() or (char == "." and self._peek(1).isdigit()):
                self._read_number(line, column)
            elif char.isalpha() or char == "_":
                self._read_word(line, column)
            elif char == '"':
                self._read_string(line, column)
            elif char in SINGLE_CHAR_TOKENS:
                self._advance()
                self._add(SINGLE_CHAR_TOKENS[char], None, line, column)
            elif char in "=!<>":
                self._read_comparison(line, column)
            else:
                raise KinemaSyntaxError(f"unexpected character '{char}'", line, column)

        self._add_newline(self.line, self.column)
        self._add(TokenType.EOF, None, self.line, self.column)
        return self.tokens

    # --- helpers for each kind of token -------------------------------------

    def _add_newline(self, line, column):
        # Blank lines and comment-only lines should not produce a pile of
        # NEWLINE tokens; one is enough to mark the end of a statement.
        if self.tokens and self.tokens[-1].type is not TokenType.NEWLINE:
            self._add(TokenType.NEWLINE, None, line, column)

    def _skip_comment(self):
        while self.pos < len(self.source) and self._peek() != "\n":
            self._advance()

    def _read_number(self, line, column):
        text = ""
        seen_dot = False
        while self._peek().isdigit() or self._peek() == ".":
            if self._peek() == ".":
                if seen_dot:
                    raise KinemaSyntaxError("a number can only have one decimal point", self.line, self.column)
                seen_dot = True
            text += self._advance()
        value = float(text) if seen_dot else int(text)
        self._add(TokenType.NUMBER, value, line, column)

    def _read_word(self, line, column):
        text = ""
        while self._peek().isalnum() or self._peek() == "_":
            text += self._advance()
        token_type = KEYWORDS.get(text, TokenType.IDENT)
        self._add(token_type, None if token_type in KEYWORDS.values() else text, line, column)

    def _read_string(self, line, column):
        self._advance()  # opening quote
        text = ""
        while self._peek() != '"':
            if self._peek() in ("", "\n"):
                raise KinemaSyntaxError("text is missing its closing quote \"", line, column)
            text += self._advance()
        self._advance()  # closing quote
        self._add(TokenType.STRING, text, line, column)

    def _read_comparison(self, line, column):
        two_chars = self._peek() + self._peek(1)
        if two_chars in COMPARISON_TOKENS:
            self._advance()
            self._advance()
            self._add(COMPARISON_TOKENS[two_chars], None, line, column)
        elif self._peek() in COMPARISON_TOKENS:
            char = self._advance()
            self._add(COMPARISON_TOKENS[char], None, line, column)
        else:
            raise KinemaSyntaxError(f"unexpected character '{self._peek()}' (did you mean '!='?)", line, column)


def tokenize(source):
    """Convenience function: turn source text into a list of tokens."""
    return Lexer(source).tokenize()
