# Kinema

[![tests](https://github.com/sarjilsajid/kinema/actions/workflows/tests.yml/badge.svg)](https://github.com/sarjilsajid/kinema/actions/workflows/tests.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

**A small programming language for robot arms**, built from scratch in Python: its own lexer, parser and interpreter, driving an animated 2-link arm through inverse kinematics.

![Kinema running pick_and_place.arm](docs/pick_and_place.gif)

Industrial robots are programmed in their own languages, such as ABB RAPID and KUKA KRL. Kinema is a compact language in the same spirit, built to show every step from program text to joint angles.

## A Kinema program

```
# pick_and_place.arm
speed 50
home

repeat 3 {
    move_to(120, 80)      # go above the part
    grip close
    move_to(-100, 60)     # carry it to the bin
    grip open
}

if reach(200, 150) {
    move_to(200, 150)
} else {
    say "Target out of reach!"
}
```

## Language at a glance

| Feature | Example |
|---|---|
| Robot commands | `home`, `move_to(120, 80)`, `grip close`, `speed 50`, `wait 0.5`, `say "done"` |
| Variables | `let height = 40`, then `height = height + 30` |
| Maths | `+ - * /` with normal precedence and brackets |
| Loops | `repeat 3 { ... }`, `while parts < 4 { ... }` |
| Conditions | `if ... { } else if ... { } else { }` with `== != < <= > >=`, `and`, `or`, `not` |
| Functions | `reach(x, y)`, `sqrt(x)`, `abs(x)` |

The full reference is in the [language guide](docs/LANGUAGE.md).

## How it works

```
program.arm ──► Lexer ──► Parser ──► Interpreter ──► Robot
               tokens    syntax tree   runs it     text or animated arm
```

| Stage | File | What it does |
|---|---|---|
| **Lexer** | `kinema/lexer.py` | Splits source text into tokens, tracking line and column for error messages |
| **Parser** | `kinema/parser.py` | A recursive-descent parser that builds a syntax tree, with correct operator precedence (`2 + 3 * 4` = `2 + (3 * 4)`) |
| **Interpreter** | `kinema/interpreter.py` | Walks the tree: variables, maths, loops, conditions and short-circuit logic, with clear runtime errors |
| **Robot** | `kinema/robot.py` | Arm model: checks every move against the workspace (20 to 220 mm) and stops before unsafe moves |
| **Kinematics** | `kinema/kinematics.py` | Closed-form inverse kinematics for a 2-link arm (law of cosines), keeping the elbow above the table |
| **Animation** | `kinema/animated_robot.py` | Smooth joint-space moves with cosine easing scaled by `speed`, drawn with matplotlib and exportable as a GIF |

The interpreter talks to a `Robot` interface, so the same program runs unchanged on the text robot (used by the tests) or the animated arm, much as real robot software switches between a simulator and hardware.

### Clear errors

Mistakes are reported with the exact location:

```
typo.arm, line 3, column 14: unexpected character '@'
Stopped: out_of_reach.arm, line 5: (300, 50) is out of reach: the arm reaches 20 to 220 mm from its base
```

### See inside the language

```
$ python3 -m kinema --tree examples/variables.arm
Program
  Let height = 40
  Let parts = 0
  While (parts < 4)
    Command move_to(150, height)
    Command grip(open)
    Assign height = (height + 30)
    Assign parts = (parts + 1)
  If ((parts == 4) and (height > 150))
    Command say("Stack complete")
  Else
    Command say("Something went wrong")
  Command home()
```

## Examples

| Program | Shows |
|---|---|
| [`hello.arm`](examples/hello.arm) | The basics |
| [`pick_and_place.arm`](examples/pick_and_place.arm) | `repeat`, gripper, `if/else` with `reach()` |
| [`palletising.arm`](examples/palletising.arm) | Nested loops filling a 3 x 2 pallet ([animation](docs/palletising.gif)) |
| [`draw_square.arm`](examples/draw_square.arm) | Tracing a path from variables |
| [`variables.arm`](examples/variables.arm) | `let`, `while`, `and` |
| [`reach_test.arm`](examples/reach_test.arm) | Exploring the workspace safely with `while reach(...)` |
| [`out_of_reach.arm`](examples/out_of_reach.arm) | The safety stop |
| [`typo.arm`](examples/typo.arm) | A syntax error message |

## Try it

Requires Python 3.10+. Text output needs nothing else; the animation needs matplotlib:

```bash
git clone https://github.com/sarjilsajid/kinema.git
cd kinema
python3 -m pip install -r requirements.txt

python3 -m kinema examples/pick_and_place.arm           # run with text output
python3 -m kinema --show examples/palletising.arm       # watch the arm
python3 -m kinema --gif arm.gif examples/draw_square.arm  # save a GIF
python3 -m kinema --tokens examples/hello.arm           # see the lexer's tokens
python3 -m unittest                                     # run the tests
```

## Testing

74 unit tests cover the lexer, parser, interpreter, kinematics and every example program. GitHub Actions runs them on Python 3.10 to 3.13 on every push.

## Ideas for later

- `move_line(x, y)` for straight-line tool paths (Cartesian interpolation)
- User-defined procedures
- A 3-link arm with tool orientation
- Sending the arm's position over MQTT to a live dashboard

## Author

**Sarjil Ahmad**, MSc Mechatronics and Robotics Engineering, University of Leeds
[LinkedIn](https://www.linkedin.com/in/sarjil-ahmad) · [GitHub](https://github.com/sarjilsajid)

Licensed under the MIT License.
