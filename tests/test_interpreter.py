"""Tests for the interpreter and the text robot."""

import unittest

from kinema.errors import KinemaRuntimeError
from kinema.interpreter import Interpreter
from kinema.parser import parse
from kinema.robot import TextRobot


def run(source):
    robot = TextRobot(echo=False)
    interpreter = Interpreter(robot)
    interpreter.run(parse(source))
    return interpreter, robot.log


class TestValues(unittest.TestCase):
    def test_arithmetic_and_precedence(self):
        interp, _ = run("let a = 2 + 3 * 4\nlet b = (2 + 3) * 4\nlet c = 7 / 2\nlet d = 8 / 2")
        self.assertEqual(interp.variables, {"a": 14, "b": 20, "c": 3.5, "d": 4})

    def test_variables_change(self):
        interp, _ = run("let x = 1\nx = x + 10")
        self.assertEqual(interp.variables["x"], 11)

    def test_text_joins_with_plus(self):
        _, log = run('say "pick" + "ed"')
        self.assertEqual(log, ['says "picked"'])

    def test_say_joins_several_values(self):
        _, log = run('let n = 3\nsay "parts:", n, true')
        self.assertEqual(log, ['says "parts: 3 true"'])

    def test_functions(self):
        interp, _ = run("let r = sqrt(16)\nlet a = abs(-5)\nlet ok = reach(100, 100)\nlet far = reach(500, 0)")
        self.assertEqual(interp.variables, {"r": 4.0, "a": 5, "ok": True, "far": False})


class TestControlFlow(unittest.TestCase):
    def test_repeat(self):
        interp, _ = run("let n = 0\nrepeat 4 {\n n = n + 1\n}")
        self.assertEqual(interp.variables["n"], 4)

    def test_repeat_zero_times(self):
        _, log = run("repeat 0 {\n home\n}")
        self.assertEqual(log, [])

    def test_while(self):
        interp, _ = run("let n = 1\nwhile n < 100 {\n n = n * 2\n}")
        self.assertEqual(interp.variables["n"], 128)

    def test_if_else_chain(self):
        _, log = run('let x = 2\nif x == 1 {\n say "one"\n} else if x == 2 {\n say "two"\n} else {\n say "many"\n}')
        self.assertEqual(log, ['says "two"'])

    def test_and_or_short_circuit(self):
        # The right side would fail (dividing by zero) if it were evaluated.
        interp, _ = run("let a = false and 1 / 0 > 1\nlet b = true or 1 / 0 > 1")
        self.assertEqual(interp.variables, {"a": False, "b": True})


class TestRobot(unittest.TestCase):
    def test_commands_drive_the_robot(self):
        _, log = run("speed 50\nhome\nmove_to(120, 80)\ngrip close\nwait 0.5")
        self.assertEqual(log, [
            "speed set to 50%",
            "home     arm at (0, 220)",
            "move_to  arm at (120, 80)",
            "gripper closed",
            "waiting 0.5 s",
        ])

    def test_grip_accepts_a_variable(self):
        _, log = run('let state = "open"\ngrip state')
        self.assertEqual(log, ["gripper open"])


class TestRuntimeErrors(unittest.TestCase):
    def assertRuntimeError(self, source, message, line):
        with self.assertRaises(KinemaRuntimeError) as caught:
            run(source)
        self.assertIn(message, str(caught.exception))
        self.assertEqual(caught.exception.line, line)

    def test_out_of_reach(self):
        self.assertRuntimeError("home\nmove_to(300, 0)", "out of reach", 2)

    def test_too_close_to_the_base(self):
        self.assertRuntimeError("move_to(5, 5)", "out of reach", 1)

    def test_unknown_variable(self):
        self.assertRuntimeError("move_to(x, 10)", "no variable named 'x'", 1)

    def test_assign_before_let(self):
        self.assertRuntimeError("x = 5", "create it first with let x", 1)

    def test_let_twice(self):
        self.assertRuntimeError("let x = 1\nlet x = 2", "already exists", 2)

    def test_divide_by_zero(self):
        self.assertRuntimeError("let x = 0\nlet y = 10 / x", "divide by zero", 2)

    def test_wrong_number_of_arguments(self):
        self.assertRuntimeError("move_to(10)", "needs 2 values, but got 1", 1)

    def test_unknown_command(self):
        self.assertRuntimeError("fly_to(1, 2)", "unknown command 'fly_to'", 1)

    def test_wrong_type(self):
        self.assertRuntimeError('let x = "five" * 2', "can't use '*'", 1)

    def test_bad_grip_word(self):
        self.assertRuntimeError("grip tight", "must be 'open' or 'close'", 1)

    def test_condition_must_be_true_or_false(self):
        self.assertRuntimeError("if 5 {\n home\n}", "needs a true/false condition", 1)

    def test_speed_limits(self):
        self.assertRuntimeError("speed 150", "between 1 and 100", 1)

    def test_endless_while_is_stopped(self):
        self.assertRuntimeError("while true {\n wait 0\n}", "may never stop", 1)

    def test_using_a_command_as_a_variable(self):
        self.assertRuntimeError("let home = 5", "built-in name", 1)


if __name__ == "__main__":
    unittest.main()
