# Kinema

**A small programming language for robot arms**, written in Python. Kinema has its own lexer, parser and interpreter, and drives an animated 2-link robot arm using inverse kinematics.

Industrial robots are programmed in their own languages, such as ABB RAPID and KUKA KRL. Kinema is a compact, readable language in the same spirit, built from scratch to show how a robot programming language works from source text to joint angles.

![Kinema running pick_and_place.arm](docs/pick_and_place.gif)

> 🚧 **Work in progress:** the project is being built in phases. See the roadmap below.

## What a Kinema program looks like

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
| Variables | `let height = 40` then `height = height + 30` |
| Maths | `+ - * /` with normal precedence and brackets |
| Loops | `repeat 3 { ... }`, `while parts < 4 { ... }` |
| Conditions | `if ... { } else if ... { } else { }` with `== != < <= > >=`, `and`, `or`, `not` |
| Functions | `reach(x, y)`, `sqrt(x)`, `abs(x)` |
| Comments | `# anything after a hash` |

## How it works

| Stage | What it does |
|---|---|
| **Lexer** | Splits source text into tokens: `move_to`, `(`, `120`, … |
| **Parser** | A recursive-descent parser that checks the grammar and builds a syntax tree, with correct operator precedence (`2 + 3 * 4` = `2 + (3 * 4)`) |
| **Interpreter** | Walks the tree and runs it: variables, maths, loops, conditions, and robot commands checked against the arm's reach, with clear runtime errors |
| **Arm simulator** | Closed-form inverse kinematics for a 2-link planar arm (law of cosines, elbow kept above the table), smooth joint-space moves with cosine easing scaled by `speed`, and a matplotlib animation that can be saved as a GIF |

## Roadmap

- [x] Phase 1: project setup, command-line entry point, tests
- [x] Phase 2: lexer, with line and column numbers in every error
- [x] Phase 3: parser (`repeat`, `while`, `if/else`, variables, operator precedence)
- [x] Phase 4: interpreter: variables, loops, conditions, reach checks and clear runtime errors
- [x] Phase 5: 2-link arm simulator: inverse kinematics, smooth joint-space motion, animation and GIF export
- [ ] Phase 6: examples, documentation and demo GIF

## Try it

Requires Python 3.10+. The text version needs nothing else; the animation needs matplotlib:

```bash
python3 -m pip install -r requirements.txt
```

Watch the arm, or save the motion as a GIF:

```bash
python3 -m kinema --show examples/pick_and_place.arm
python3 -m kinema --gif arm.gif examples/variables.arm
```

Other commands:

```bash
python3 -m kinema examples/pick_and_place.arm           # run a program
python3 -m kinema examples/out_of_reach.arm             # see the arm's safety check
python3 -m kinema --tokens examples/pick_and_place.arm  # see how the lexer reads it
python3 -m kinema --tree examples/variables.arm         # see the parser's syntax tree
python3 -m kinema examples/typo.arm                     # see an error message
python3 -m unittest                                     # run the tests
```

Errors point to the exact spot:

```
typo.arm, line 3, column 14: unexpected character '@'
```

Running a program shows what the arm does, step by step:

```
Running pick_and_place.arm
  → speed set to 50%
  → home     arm at (0, 220)
  → move_to  arm at (120, 80)
  → gripper closed
  → move_to  arm at (-100, 60)
  → gripper open
  ...
  → says "Target out of reach!"
Done.
```

The interpreter checks every move against the arm's real reach (a 120 mm upper arm and a 100 mm forearm can reach 20 to 220 mm from the base) and stops safely before an impossible move:

```
Stopped: out_of_reach.arm, line 5: (300, 50) is out of reach: the arm reaches 20 to 220 mm from its base
```

The parser turns a program into a syntax tree:

```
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

## Author

**Sarjil Ahmad**, MSc Mechatronics and Robotics Engineering, University of Leeds
[LinkedIn](https://www.linkedin.com/in/sarjil-ahmad) · [GitHub](https://github.com/sarjilsajid)

Licensed under the MIT License.
