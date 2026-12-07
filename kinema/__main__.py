"""Command-line entry point.

Usage:
    python3 -m kinema examples/hello.arm            # check a program
    python3 -m kinema --tokens examples/hello.arm   # show its tokens
"""

import sys
from pathlib import Path

from kinema import __version__
from kinema.errors import KinemaError
from kinema.lexer import TokenType, tokenize


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)

    show_tokens = "--tokens" in argv
    if show_tokens:
        argv.remove("--tokens")

    if not argv or argv[0] in ("-h", "--help"):
        print(f"Kinema {__version__}")
        print("Usage: python3 -m kinema [--tokens] <program.arm>")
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
    except KinemaError as error:
        print(f"{path.name}, {error}")
        return 1

    # Phase 2: the parser and interpreter aren't built yet, so for now we
    # show what the lexer understood.
    if show_tokens:
        current_line = None
        for token in tokens:
            if token.type in (TokenType.NEWLINE, TokenType.EOF):
                continue
            if token.line != current_line:
                current_line = token.line
                print(f"\n  line {current_line:>2}: ", end="")
            print(repr(token), end="  ")
        print()
    else:
        count = sum(1 for t in tokens if t.type not in (TokenType.NEWLINE, TokenType.EOF))
        print(f"Kinema {__version__}: '{path.name}' is valid ({count} tokens). Use --tokens to see them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
