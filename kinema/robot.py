"""The robot that Kinema programs control.

`Robot` describes what every robot must be able to do. `TextRobot` is the
simplest version: it checks each move against the arm's reach and prints
what the arm would do. Phase 5 adds an animated arm with the same methods,
so programs run unchanged on either.

The arm is a 2-link planar arm: a shoulder at (0, 0), an upper link of
length L1 and a forearm of length L2. A point (x, y) can be reached only
if its distance from the shoulder lies between |L1 - L2| and L1 + L2.
"""

import math

from kinema.errors import KinemaRuntimeError

UPPER_ARM = 120.0   # mm
FOREARM = 100.0     # mm


class Robot:
    def __init__(self, upper_arm=UPPER_ARM, forearm=FOREARM):
        self.upper_arm = upper_arm
        self.forearm = forearm
        self.position = self.home_position()
        self.speed_percent = 100
        self.gripper = "open"

    # --- geometry ------------------------------------------------------------

    def home_position(self):
        """Arm pointing straight up."""
        return (0.0, self.upper_arm + self.forearm)

    def can_reach(self, x, y):
        distance = math.hypot(x, y)
        return abs(self.upper_arm - self.forearm) <= distance <= self.upper_arm + self.forearm

    # --- commands (subclasses override the _show_* methods) ------------------

    def home(self, line):
        self.position = self.home_position()
        self._show_move("home", self.position, line)

    def move_to(self, x, y, line):
        if not self.can_reach(x, y):
            reach = self.upper_arm + self.forearm
            raise KinemaRuntimeError(
                f"({format_number(x)}, {format_number(y)}) is out of reach: "
                f"the arm reaches {format_number(abs(self.upper_arm - self.forearm))}"
                f" to {format_number(reach)} mm from its base",
                line,
            )
        self.position = (x, y)
        self._show_move("move_to", self.position, line)

    def set_speed(self, percent, line):
        if not 1 <= percent <= 100:
            raise KinemaRuntimeError(f"speed must be between 1 and 100, not {format_number(percent)}", line)
        self.speed_percent = percent
        self._show(f"speed set to {format_number(percent)}%")

    def grip(self, state, line):
        if state not in ("open", "close"):
            raise KinemaRuntimeError(f"grip must be 'open' or 'close', not '{state}'", line)
        self.gripper = state
        self._show(f"gripper {'closed' if state == 'close' else 'open'}")

    def wait(self, seconds, line):
        if seconds < 0:
            raise KinemaRuntimeError("wait time can't be negative", line)
        self._show(f"waiting {format_number(seconds)} s")

    def say(self, text, line):
        self._show(f'says "{text}"')

    # --- output --------------------------------------------------------------

    def _show_move(self, command, position, line):
        x, y = position
        self._show(f"{command:<8} arm at ({format_number(x)}, {format_number(y)})")

    def _show(self, message):
        raise NotImplementedError


class TextRobot(Robot):
    """Prints every action, and keeps a log that the tests can check."""

    def __init__(self, *args, echo=True, **kwargs):
        self.echo = echo
        self.log = []
        super().__init__(*args, **kwargs)

    def _show(self, message):
        self.log.append(message)
        if self.echo:
            print(f"  → {message}")


def format_number(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, float):
        return f"{value:.2f}".rstrip("0").rstrip(".")
    return str(value)
