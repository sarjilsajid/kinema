# The Kinema language guide

Kinema programs are plain text files ending in `.arm`. Each instruction goes on its own line, and anything after `#` is a comment.

## The arm

Kinema drives a 2-link planar arm standing on a table:

- shoulder at (0, 0), upper arm 120 mm, forearm 100 mm
- reachable area: anywhere from **20 mm to 220 mm** from the shoulder
- home position: pointing straight up, tool at (0, 220)
- the elbow always stays above the table

Every move is checked before it happens. An unreachable target stops the program with an error instead of moving.

## Robot commands

| Command | What it does |
|---|---|
| `home` | Move to the home position |
| `move_to(x, y)` | Move the tool to (x, y), in millimetres |
| `grip open` / `grip close` | Open or close the gripper |
| `speed 50` | Set joint speed as a percentage, from 1 to 100 (default 100) |
| `wait 0.5` | Pause for a number of seconds |
| `say "text", value, ...` | Print a message; values are joined with spaces |

Commands with one value can be written with or without brackets: `speed 50` and `speed(50)` are the same.

## Values

| Type | Examples |
|---|---|
| Numbers | `120`, `-45`, `0.5`, `.25` |
| Text | `"Pallet full"` (double quotes) |
| True/false | `true`, `false` |

## Variables

```
let height = 40          # create a variable
height = height + 30     # change it
```

A variable must be created with `let` before it is changed, and can only be created once. Built-in names such as `home` or `reach` can't be used as variables.

## Maths and comparisons

| Operators | Meaning |
|---|---|
| `+ - * /` | Arithmetic (`+` also joins text) |
| `== != < <= > >=` | Comparisons, giving true or false |
| `and or not` | Logic |

Precedence follows normal maths: `2 + 3 * 4` is 14. Use brackets to change it: `(2 + 3) * 4` is 20. `and` and `or` only evaluate their right side when needed.

## Functions

| Function | Returns |
|---|---|
| `reach(x, y)` | `true` if the arm can reach (x, y) |
| `sqrt(n)` | Square root |
| `abs(n)` | Absolute value |

## Loops

```
repeat 3 {
    grip close
    grip open
}

while parts < 4 {
    parts = parts + 1
}
```

`repeat` needs a whole number. A `while` loop that runs 10,000 times is stopped, in case it never ends.

## Conditions

```
if reach(200, 150) {
    move_to(200, 150)
} else if reach(150, 150) {
    move_to(150, 150)
} else {
    say "Target out of reach!"
}
```

`else` can go on the same line as `}` or on the next line.

## Errors

Kinema reports the file, line and (for typing mistakes) column of every problem:

```
typo.arm, line 3, column 14: unexpected character '@'
Stopped: out_of_reach.arm, line 5: (300, 50) is out of reach: the arm reaches 20 to 220 mm from its base
```

## Running programs

```bash
python3 -m kinema program.arm                  # run, with text output
python3 -m kinema --show program.arm           # run and watch the arm
python3 -m kinema --gif out.gif program.arm    # save the motion as a GIF
python3 -m kinema --tokens program.arm         # show the lexer's tokens
python3 -m kinema --tree program.arm           # show the parser's syntax tree
```
