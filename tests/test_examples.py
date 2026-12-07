"""Every example program should run from start to finish, apart from the two
that demonstrate error messages."""

import unittest
from pathlib import Path

from kinema.errors import KinemaRuntimeError, KinemaSyntaxError
from kinema.interpreter import Interpreter
from kinema.parser import parse
from kinema.robot import TextRobot

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
SHOWS_AN_ERROR = {"typo.arm": KinemaSyntaxError, "out_of_reach.arm": KinemaRuntimeError}


class TestExamples(unittest.TestCase):
    def test_examples_run(self):
        programs = sorted(EXAMPLES.glob("*.arm"))
        self.assertGreaterEqual(len(programs), 7)
        for program in programs:
            with self.subTest(program=program.name):
                source = program.read_text()
                if program.name in SHOWS_AN_ERROR:
                    with self.assertRaises(SHOWS_AN_ERROR[program.name]):
                        Interpreter(TextRobot(echo=False)).run(parse(source))
                else:
                    Interpreter(TextRobot(echo=False)).run(parse(source))

    def test_palletising_places_six_parts(self):
        robot = TextRobot(echo=False)
        interpreter = Interpreter(robot)
        interpreter.run(parse((EXAMPLES / "palletising.arm").read_text()))
        self.assertEqual(interpreter.variables["placed"], 6)
        self.assertEqual(robot.log.count("gripper open"), 6)


if __name__ == "__main__":
    unittest.main()
