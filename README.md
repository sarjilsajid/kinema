# Kinema

**A small programming language for robot arms**, written in Python. Kinema has its own lexer, parser and interpreter, and drives an animated 2-link robot arm using inverse kinematics.

Industrial robots are programmed in their own languages, such as ABB RAPID and KUKA KRL. Kinema is a compact, readable language in the same spirit, built from scratch to show how a robot programming language works from source text to joint angles.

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

## How it works

| Stage | What it does |
|---|---|
| **Lexer** | Splits source text into tokens: `move_to`, `(`, `120`, … |
| **Parser** | A recursive-descent parser that checks the grammar and builds a syntax tree, with correct operator precedence (`2 + 3 * 4` = `2 + (3 * 4)`) |
| **Interpreter** | Walks the tree and executes each instruction, with clear error messages |
| **Arm simulator** | Inverse kinematics for a 2-link planar arm, reach limits and a matplotlib animation |

## Roadmap

- [x] Phase 1: project setup, command-line entry point, tests
- [x] Phase 2: lexer, with line and column numbers in every error
- [x] Phase 3: parser (`repeat`, `while`, `if/else`, variables, operator precedence)
- [ ] Phase 4: interpreter and error messages
- [ ] Phase 5: 2-link arm simulator with inverse kinematics and animation
- [ ] Phase 6: examples, documentation and demo GIF

## Try it

Requires Python 3.10+.

```bash
python3 -m kinema examples/hello.arm                    # check a program
python3 -m kinema --tokens examples/pick_and_place.arm  # see how the lexer reads it
python3 -m kinema --tree examples/variables.arm         # see the parser's syntax tree
python3 -m kinema examples/typo.arm                     # see an error message
python3 -m unittest                                     # run the tests
```

Errors point to the exact spot:

```
typo.arm, line 3, column 14: unexpected character '@'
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
