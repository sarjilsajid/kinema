"""The interpreter: walks the syntax tree and runs the program.

It keeps track of variables, does the maths, repeats loops, picks the
right branch of `if`, and sends robot commands to a `Robot`.
"""

import math

from kinema import ast
from kinema.errors import KinemaRuntimeError
from kinema.robot import TextRobot, format_number

MAX_LOOP_STEPS = 10_000   # stops a `while` that never ends from freezing the program

# Commands that accept a bare word, such as `grip close`.
WORD_COMMANDS = {"grip"}


class Interpreter:
    def __init__(self, robot=None):
        self.robot = robot if robot is not None else TextRobot()
        self.variables = {}

        # name: (number of arguments, function)
        self.commands = {
            "home": (0, lambda line: self.robot.home(line)),
            "move_to": (2, lambda x, y, line: self.robot.move_to(
                self._number(x, "move_to", line), self._number(y, "move_to", line), line)),
            "speed": (1, lambda v, line: self.robot.set_speed(self._number(v, "speed", line), line)),
            "grip": (1, lambda state, line: self.robot.grip(str(state), line)),
            "wait": (1, lambda s, line: self.robot.wait(self._number(s, "wait", line), line)),
            "say": (None, lambda *args: self.robot.say(" ".join(to_text(a) for a in args[:-1]), args[-1])),
        }
        self.functions = {
            "reach": (2, lambda x, y, line: self.robot.can_reach(
                self._number(x, "reach", line), self._number(y, "reach", line))),
            "sqrt": (1, lambda v, line: self._sqrt(v, line)),
            "abs": (1, lambda v, line: abs(self._number(v, "abs", line))),
        }

    # --- running statements --------------------------------------------------

    def run(self, program):
        self._run_block(program.body)

    def _run_block(self, statements):
        for statement in statements:
            self._execute(statement)

    def _execute(self, node):
        if isinstance(node, ast.Command):
            self._run_command(node)
        elif isinstance(node, ast.Let):
            if node.name in self.variables:
                raise KinemaRuntimeError(
                    f"variable '{node.name}' already exists (to change it, write {node.name} = ...)", node.line)
            self._check_not_reserved(node.name, node.line)
            self.variables[node.name] = self._evaluate(node.value)
        elif isinstance(node, ast.Assign):
            if node.name not in self.variables:
                raise KinemaRuntimeError(
                    f"no variable named '{node.name}' (create it first with let {node.name} = ...)", node.line)
            self.variables[node.name] = self._evaluate(node.value)
        elif isinstance(node, ast.Repeat):
            count = self._evaluate(node.count)
            if not is_number(count) or count < 0 or float(count) != int(count):
                raise KinemaRuntimeError(
                    f"repeat needs a whole number of times, not {describe_value(count)}", node.line)
            for _ in range(int(count)):
                self._run_block(node.body)
        elif isinstance(node, ast.While):
            steps = 0
            while self._condition(node.condition, "while"):
                steps += 1
                if steps > MAX_LOOP_STEPS:
                    raise KinemaRuntimeError(
                        f"the while loop has run {MAX_LOOP_STEPS:,} times; it may never stop", node.line)
                self._run_block(node.body)
        elif isinstance(node, ast.If):
            if self._condition(node.condition, "if"):
                self._run_block(node.then_body)
            else:
                self._run_block(node.else_body)
        else:
            raise TypeError(f"unknown statement {node!r}")

    def _run_command(self, node):
        if node.name not in self.commands:
            hint = " (it's a function: use it inside if, let or while)" if node.name in self.functions else ""
            raise KinemaRuntimeError(f"unknown command '{node.name}'{hint}", node.line)
        arg_count, handler = self.commands[node.name]
        if arg_count is not None and len(node.args) != arg_count:
            raise KinemaRuntimeError(
                f"'{node.name}' needs {plural(arg_count, 'value')}, but got {len(node.args)}", node.line)
        if arg_count is None and not node.args:
            raise KinemaRuntimeError(f"'{node.name}' needs something to say", node.line)
        allow_words = node.name in WORD_COMMANDS
        args = [self._evaluate(a, allow_words) for a in node.args]
        handler(*args, node.line)

    def _condition(self, node, owner):
        value = self._evaluate(node)
        if not isinstance(value, bool):
            raise KinemaRuntimeError(f"'{owner}' needs a true/false condition, not {describe_value(value)}", node.line)
        return value

    def _check_not_reserved(self, name, line):
        if name in self.commands or name in self.functions:
            raise KinemaRuntimeError(f"'{name}' is a built-in name and can't be used as a variable", line)

    # --- evaluating expressions ---------------------------------------------

    def _evaluate(self, node, allow_words=False):
        if isinstance(node, (ast.Number, ast.String, ast.Boolean)):
            return node.value
        if isinstance(node, ast.Name):
            if node.name in self.variables:
                return self.variables[node.name]
            if allow_words:
                return node.name
            raise KinemaRuntimeError(f"no variable named '{node.name}'", node.line)
        if isinstance(node, ast.Unary):
            value = self._evaluate(node.operand)
            if node.operator == "-":
                return -self._number(value, "'-'", node.line)
            if not isinstance(value, bool):
                raise KinemaRuntimeError(f"'not' needs true or false, not {describe_value(value)}", node.line)
            return not value
        if isinstance(node, ast.Binary):
            return self._binary(node)
        if isinstance(node, ast.Call):
            return self._call(node)
        raise TypeError(f"unknown expression {node!r}")

    def _binary(self, node):
        op = node.operator

        # `and` / `or` only look at the right side when they need to.
        if op in ("and", "or"):
            left = self._evaluate(node.left)
            self._require_bool(left, op, node.line)
            if (op == "and" and not left) or (op == "or" and left):
                return left
            right = self._evaluate(node.right)
            self._require_bool(right, op, node.line)
            return right

        left = self._evaluate(node.left)
        right = self._evaluate(node.right)

        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if op == "+" and isinstance(left, str) and isinstance(right, str):
            return left + right

        if not (is_number(left) and is_number(right)):
            raise KinemaRuntimeError(
                f"can't use '{op}' with {describe_value(left)} and {describe_value(right)}", node.line)

        if op == "+":
            return left + right
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            if right == 0:
                raise KinemaRuntimeError("can't divide by zero", node.line)
            result = left / right
            return int(result) if result.is_integer() else result
        if op == "<":
            return left < right
        if op == "<=":
            return left <= right
        if op == ">":
            return left > right
        if op == ">=":
            return left >= right
        raise TypeError(f"unknown operator {op}")

    def _call(self, node):
        if node.name not in self.functions:
            hint = " (it's a command: put it on its own line)" if node.name in self.commands else ""
            raise KinemaRuntimeError(f"unknown function '{node.name}'{hint}", node.line)
        arg_count, function = self.functions[node.name]
        if len(node.args) != arg_count:
            raise KinemaRuntimeError(
                f"'{node.name}' needs {plural(arg_count, 'value')}, but got {len(node.args)}", node.line)
        args = [self._evaluate(a) for a in node.args]
        return function(*args, node.line)

    # --- small helpers ------------------------------------------------------

    def _number(self, value, owner, line):
        if not is_number(value):
            raise KinemaRuntimeError(f"{owner} needs a number, not {describe_value(value)}", line)
        return value

    def _require_bool(self, value, op, line):
        if not isinstance(value, bool):
            raise KinemaRuntimeError(f"'{op}' needs true or false, not {describe_value(value)}", line)

    def _sqrt(self, value, line):
        value = self._number(value, "sqrt", line)
        if value < 0:
            raise KinemaRuntimeError("can't take the square root of a negative number", line)
        return math.sqrt(value)


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def to_text(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if is_number(value):
        return format_number(value)
    return str(value)


def describe_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if is_number(value):
        return f"the number {format_number(value)}"
    return f'the text "{value}"'


def plural(count, word):
    return f"{count} {word}" + ("" if count == 1 else "s")


def run(program, robot=None):
    """Convenience function: run a parsed program."""
    interpreter = Interpreter(robot)
    interpreter.run(program)
    return interpreter
