"""Command-line entry point.

Usage:
    python3 -m kinema examples/hello.arm            # check a program
    python3 -m kinema --tokens examples/hello.arm   # show the lexer's tokens
    python3 -m kinema --tree examples/hello.arm     # show the parser's syntax tree
"""

import sys
from pathlib import Path

from kinema import __version__
from kinema.ast import format_tree
from kinema.errors import KinemaError
from kinema.lexer import TokenType, tokenize
from kinema.parser import Parser

OPTIONS = ("--tokens", "--tree")


def print_tokens(tokens):
    current_line = None
    for token in tokens:
        if token.type in (TokenType.NEWLINE, TokenType.EOF):
            continue
        if token.line != current_line:
            current_line = token.line
            print(f"\n  line {current_line:>2}: ", end="")
        print(repr(token), end="  ")
    print()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    options = {arg for arg in argv if arg in OPTIONS}
    argv = [arg for arg in argv if arg not in OPTIONS]

    if not argv or argv[0] in ("-h", "--help"):
        print(f"Kinema {__version__}")
        print("Usage: python3 -m kinema [--tokens | --tree] <program.arm>")
        return 0

    path = Path(argv[0])
    if path.suffix != ".arm":
        print(f"Error: Kinema programs end in .arm (got '{path.name}')")
        return 1
    if not path.exists():
        print(f"Error: file not found: {path}")
        return 1

    source = path.read_text(encoding="utf-8")

    try:
        tokens = tokenize(source)
        if "--tokens" in options:
            print_tokens(tokens)
            return 0
        program = Parser(tokens).parse()
    except KinemaError as error:
        print(f"{path.name}, {error}")
        return 1

    # Phase 3: the interpreter isn't built yet, so for now we show what the
    # parser understood.
    if "--tree" in options:
        print(format_tree(program))
    else:
        print(
            f"Kinema {__version__}: '{path.name}' is valid "
            f"({len(program.body)} top-level instructions). Use --tree to see its structure."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
