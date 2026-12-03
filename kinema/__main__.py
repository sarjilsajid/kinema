"""Command-line entry point.

Usage:
    python3 -m kinema examples/hello.arm
"""

import sys
from pathlib import Path

from kinema import __version__


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv

    if not argv or argv[0] in ("-h", "--help"):
        print(f"Kinema {__version__}")
        print("Usage: python3 -m kinema <program.arm>")
        return 0

    path = Path(argv[0])
    if path.suffix != ".arm":
        print(f"Error: Kinema programs end in .arm (got '{path.name}')")
        return 1
    if not path.exists():
        print(f"Error: file not found: {path}")
        return 1

    source = path.read_text(encoding="utf-8")
    lines = [line for line in source.splitlines() if line.strip() and not line.strip().startswith("#")]

    # Phase 1: the language itself isn't built yet, so for now we just
    # read the program and report what we found. The lexer (Phase 2),
    # parser (Phase 3) and interpreter (Phase 4) will replace this.
    print(f"Kinema {__version__}: read '{path.name}' ({len(lines)} instruction lines)")
    for number, line in enumerate(lines, start=1):
        print(f"  {number:>2} | {line.strip()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
