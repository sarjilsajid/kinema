"""The syntax tree: the shapes a Kinema program can be built from.

The parser turns a flat list of tokens into a tree of these nodes. For
example,

    repeat 3 {
        move_to(120, 80)
    }

becomes

    Repeat(count=Number(3), body=[Command('move_to', [Number(120), Number(80)])])

Every node keeps the line it came from, so runtime errors can point at it.
"""

from dataclasses import dataclass, field


# --- Expressions: things that produce a value --------------------------------

@dataclass
class Number:
    value: float
    line: int = 0


@dataclass
class String:
    value: str
    line: int = 0


@dataclass
class Boolean:
    value: bool
    line: int = 0


@dataclass
class Name:
    """A variable name, or a bare word such as `close` in `grip close`."""
    name: str
    line: int = 0


@dataclass
class Unary:
    operator: str        # "-" or "not"
    operand: object
    line: int = 0


@dataclass
class Binary:
    left: object
    operator: str        # + - * / == != < <= > >= and or
    right: object
    line: int = 0


@dataclass
class Call:
    """A function used inside an expression, such as reach(200, 150)."""
    name: str
    args: list
    line: int = 0


# --- Statements: things that do something ------------------------------------

@dataclass
class Let:
    name: str
    value: object
    line: int = 0


@dataclass
class Assign:
    name: str
    value: object
    line: int = 0


@dataclass
class Command:
    """A robot instruction: home, speed 50, grip close, move_to(120, 80)..."""
    name: str
    args: list
    line: int = 0


@dataclass
class Repeat:
    count: object
    body: list
    line: int = 0


@dataclass
class While:
    condition: object
    body: list
    line: int = 0


@dataclass
class If:
    condition: object
    then_body: list
    else_body: list = field(default_factory=list)
    line: int = 0


@dataclass
class Program:
    body: list


# --- Pretty printer (used by `python3 -m kinema --tree`) ----------------------

def format_expr(node):
    if isinstance(node, Number):
        value = node.value
        return str(int(value)) if float(value).is_integer() else str(value)
    if isinstance(node, String):
        return f'"{node.value}"'
    if isinstance(node, Boolean):
        return "true" if node.value else "false"
    if isinstance(node, Name):
        return node.name
    if isinstance(node, Unary):
        space = " " if node.operator == "not" else ""
        return f"({node.operator}{space}{format_expr(node.operand)})"
    if isinstance(node, Binary):
        return f"({format_expr(node.left)} {node.operator} {format_expr(node.right)})"
    if isinstance(node, Call):
        return f"{node.name}({', '.join(format_expr(a) for a in node.args)})"
    raise TypeError(f"not an expression: {node!r}")


def format_tree(program):
    lines = ["Program"]

    def walk(statements, indent):
        pad = "  " * indent
        for node in statements:
            if isinstance(node, Command):
                args = ", ".join(format_expr(a) for a in node.args)
                lines.append(f"{pad}Command {node.name}({args})")
            elif isinstance(node, Let):
                lines.append(f"{pad}Let {node.name} = {format_expr(node.value)}")
            elif isinstance(node, Assign):
                lines.append(f"{pad}Assign {node.name} = {format_expr(node.value)}")
            elif isinstance(node, Repeat):
                lines.append(f"{pad}Repeat {format_expr(node.count)} times")
                walk(node.body, indent + 1)
            elif isinstance(node, While):
                lines.append(f"{pad}While {format_expr(node.condition)}")
                walk(node.body, indent + 1)
            elif isinstance(node, If):
                lines.append(f"{pad}If {format_expr(node.condition)}")
                walk(node.then_body, indent + 1)
                if node.else_body:
                    lines.append(f"{pad}Else")
                    walk(node.else_body, indent + 1)

    walk(program.body, 1)
    return "\n".join(lines)
