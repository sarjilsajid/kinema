"""Command-line entry point.

Usage:
    python3 -m kinema examples/hello.arm            # run a program (text output)
    python3 -m kinema --show examples/hello.arm     # run it and watch the arm move
    python3 -m kinema --gif arm.gif examples/hello.arm   # save the motion as a GIF
    python3 -m kinema --tokens examples/hello.arm   # show the lexer's tokens
    python3 -m kinema --tree examples/hello.arm     # show the parser's syntax tree
"""

import sys
from pathlib import Path

from kinema import __version__
from kinema.ast import format_tree
from kinema.errors import KinemaError, KinemaRuntimeError
from kinema.interpreter import Interpreter
from kinema.lexer import TokenType, tokenize
from kinema.parser import Parser

OPTIONS = ("--tokens", "--tree", "--show")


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

    gif_path = None
    if "--gif" in argv:
        index = argv.index("--gif")
        if index + 1 >= len(argv) or not argv[index + 1].endswith(".gif"):
            print("Error: --gif needs a file name ending in .gif, e.g. --gif arm.gif")
            return 1
        gif_path = argv[index + 1]
        del argv[index:index + 2]

    options = {arg for arg in argv if arg in OPTIONS}
    argv = [arg for arg in argv if arg not in OPTIONS]

    if not argv or argv[0] in ("-h", "--help"):
        print(f"Kinema {__version__}")
        print("Usage: python3 -m kinema [--tokens | --tree | --show | --gif FILE.gif] <program.arm>")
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
        if "--tree" in options:
            print(format_tree(program))
            return 0
        animate = "--show" in options or gif_path is not None
        robot = make_animated_robot() if animate else None
        if animate and robot is None:
            return 1
        print(f"Running {path.name}")
        Interpreter(robot).run(program)
    except KinemaRuntimeError as error:
        print(f"Stopped: {path.name}, {error}")
        if animate and robot is not None and robot.frames:
            finish_animation(robot, path, gif_path, "--show" in options)
        return 1
    except KinemaError as error:
        print(f"{path.name}, {error}")
        return 1

    print("Done.")
    if animate:
        finish_animation(robot, path, gif_path, "--show" in options)
    return 0


def make_animated_robot():
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        print("The animation needs matplotlib. Install it with:  python3 -m pip install matplotlib")
        return None
    from kinema.animated_robot import AnimatedRobot

    return AnimatedRobot()


def finish_animation(robot, path, gif_path, show):
    title = f"Kinema: {path.name}"
    if gif_path:
        print(f"Saving animation to {gif_path} ...")
        robot.save_gif(gif_path, title)
        print(f"Saved {gif_path}")
    if show:
        robot.play(title)


if __name__ == "__main__":
    sys.exit(main())
