"""The parser: turns tokens into a syntax tree.

This is a "recursive descent" parser. Each grammar rule below has its own
method, and rules call each other just as the grammar refers to itself.

Grammar (lowest to highest precedence for expressions):

    program     := statement*
    statement   := let | assign | repeat | while | if | command
    let         := "let" NAME "=" expression
    assign      := NAME "=" expression
    repeat      := "repeat" expression block
    while       := "while" expression block
    if          := "if" expression block ("else" (if | block))?
    command     := NAME "(" arguments? ")"          e.g. move_to(120, 80)
                 | NAME arguments?                    e.g. speed 50, grip close
    block       := "{" statement* "}"

    expression  := or
    or          := and ("or" and)*
    and         := not ("and" not)*
    not         := "not" not | comparison
    comparison  := sum (("==" | "!=" | "<" | "<=" | ">" | ">=") sum)?
    sum         := product (("+" | "-") product)*
    product     := unary (("*" | "/") unary)*
    unary       := "-" unary | primary
    primary     := NUMBER | STRING | "true" | "false"
                 | NAME "(" arguments? ")" | NAME | "(" expression ")"

Because `product` sits below `sum`, `2 + 3 * 4` is read as `2 + (3 * 4)`.
"""

from kinema import ast
from kinema.errors import KinemaSyntaxError
from kinema.lexer import TokenType as T
from kinema.lexer import tokenize

COMPARISONS = {
    T.EQ: "==", T.NOT_EQ: "!=", T.LESS: "<",
    T.LESS_EQ: "<=", T.GREATER: ">", T.GREATER_EQ: ">=",
}

# Tokens that can start an expression; used to tell `home` (no arguments)
# apart from `speed 50` (one argument).
EXPRESSION_STARTS = {T.NUMBER, T.STRING, T.IDENT, T.TRUE, T.FALSE, T.MINUS, T.NOT, T.LPAREN}

TOKEN_NAMES = {
    T.LPAREN: "'('", T.RPAREN: "')'", T.LBRACE: "'{'", T.RBRACE: "'}'",
    T.COMMA: "','", T.ASSIGN: "'='", T.IDENT: "a name", T.NEWLINE: "the end of the line",
    T.EOF: "the end of the program",
}


def describe(token):
    if token.type is T.NUMBER:
        return f"the number {token.value}"
    if token.type is T.STRING:
        return f'the text "{token.value}"'
    if token.type is T.IDENT:
        return f"'{token.value}'"
    if token.type in TOKEN_NAMES:
        return TOKEN_NAMES[token.type]
    return f"'{token.type.name.lower()}'"


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # --- moving through the tokens ---------------------------------------

    def _peek(self, offset=0):
        index = min(self.pos + offset, len(self.tokens) - 1)
        return self.tokens[index]

    def _check(self, token_type):
        return self._peek().type is token_type

    def _advance(self):
        token = self._peek()
        if token.type is not T.EOF:
            self.pos += 1
        return token

    def _match(self, *token_types):
        if self._peek().type in token_types:
            return self._advance()
        return None

    def _expect(self, token_type, what):
        if self._check(token_type):
            return self._advance()
        token = self._peek()
        raise KinemaSyntaxError(f"expected {what}, but found {describe(token)}", token.line, token.column)

    def _skip_newlines(self):
        while self._match(T.NEWLINE):
            pass

    def _end_statement(self):
        if self._check(T.RBRACE) or self._check(T.EOF):
            return
        if not self._match(T.NEWLINE):
            token = self._peek()
            raise KinemaSyntaxError(
                f"expected a new line after this instruction, but found {describe(token)}",
                token.line, token.column,
            )

    # --- statements ---------------------------------------------------------

    def parse(self):
        body = []
        self._skip_newlines()
        while not self._check(T.EOF):
            if self._check(T.RBRACE):
                token = self._peek()
                raise KinemaSyntaxError("found '}' without a matching '{'", token.line, token.column)
            body.append(self._statement())
            self._skip_newlines()
        return ast.Program(body)

    def _statement(self):
        token = self._peek()
        if token.type is T.LET:
            return self._let()
        if token.type is T.REPEAT:
            return self._repeat()
        if token.type is T.WHILE:
            return self._while()
        if token.type is T.IF:
            return self._if()
        if token.type is T.IDENT:
            if self._peek(1).type is T.ASSIGN:
                return self._assign()
            return self._command()
        raise KinemaSyntaxError(
            f"expected an instruction, but found {describe(token)}", token.line, token.column
        )

    def _let(self):
        keyword = self._advance()
        name = self._expect(T.IDENT, "a variable name after 'let'")
        self._expect(T.ASSIGN, f"'=' after 'let {name.value}'")
        value = self._expression()
        self._end_statement()
        return ast.Let(name.value, value, keyword.line)

    def _assign(self):
        name = self._advance()
        self._advance()  # =
        value = self._expression()
        self._end_statement()
        return ast.Assign(name.value, value, name.line)

    def _command(self):
        name = self._advance()
        if self._match(T.LPAREN):
            args = self._arguments(T.RPAREN)
            self._expect(T.RPAREN, f"')' to close the brackets after '{name.value}'")
        elif self._peek().type in EXPRESSION_STARTS:
            args = self._arguments(None)
        else:
            args = []
        self._end_statement()
        return ast.Command(name.value, args, name.line)

    def _arguments(self, closing):
        if closing is not None and self._check(closing):
            return []
        args = [self._expression()]
        while self._match(T.COMMA):
            args.append(self._expression())
        return args

    def _repeat(self):
        keyword = self._advance()
        count = self._expression()
        body = self._block("repeat", keyword)
        return ast.Repeat(count, body, keyword.line)

    def _while(self):
        keyword = self._advance()
        condition = self._expression()
        body = self._block("while", keyword)
        return ast.While(condition, body, keyword.line)

    def _if(self):
        keyword = self._advance()
        condition = self._expression()
        then_body = self._block("if", keyword)

        # Allow `else` either on the same line as `}` or on the next line.
        saved = self.pos
        self._skip_newlines()
        if self._match(T.ELSE):
            if self._check(T.IF):
                else_body = [self._if()]
            else:
                else_body = self._block("else", self.tokens[self.pos - 1])
        else:
            self.pos = saved
            else_body = []
            self._end_statement()
        return ast.If(condition, then_body, else_body, keyword.line)

    def _block(self, owner, opener):
        self._expect(T.LBRACE, f"'{{' to start the {owner} block")
        body = []
        self._skip_newlines()
        while not self._check(T.RBRACE):
            if self._check(T.EOF):
                raise KinemaSyntaxError(
                    f"the {owner} block started on line {opener.line} is missing its closing '}}'",
                    opener.line, opener.column,
                )
            body.append(self._statement())
            self._skip_newlines()
        self._advance()  # }
        return body

    # --- expressions ----------------------------------------------------------

    def _expression(self):
        return self._or()

    def _or(self):
        node = self._and()
        while (token := self._match(T.OR)):
            node = ast.Binary(node, "or", self._and(), token.line)
        return node

    def _and(self):
        node = self._not()
        while (token := self._match(T.AND)):
            node = ast.Binary(node, "and", self._not(), token.line)
        return node

    def _not(self):
        if (token := self._match(T.NOT)):
            return ast.Unary("not", self._not(), token.line)
        return self._comparison()

    def _comparison(self):
        node = self._sum()
        if self._peek().type in COMPARISONS:
            token = self._advance()
            node = ast.Binary(node, COMPARISONS[token.type], self._sum(), token.line)
        return node

    def _sum(self):
        node = self._product()
        while (token := self._match(T.PLUS, T.MINUS)):
            operator = "+" if token.type is T.PLUS else "-"
            node = ast.Binary(node, operator, self._product(), token.line)
        return node

    def _product(self):
        node = self._unary()
        while (token := self._match(T.STAR, T.SLASH)):
            operator = "*" if token.type is T.STAR else "/"
            node = ast.Binary(node, operator, self._unary(), token.line)
        return node

    def _unary(self):
        if (token := self._match(T.MINUS)):
            return ast.Unary("-", self._unary(), token.line)
        return self._primary()

    def _primary(self):
        token = self._peek()
        if self._match(T.NUMBER):
            return ast.Number(token.value, token.line)
        if self._match(T.STRING):
            return ast.String(token.value, token.line)
        if self._match(T.TRUE):
            return ast.Boolean(True, token.line)
        if self._match(T.FALSE):
            return ast.Boolean(False, token.line)
        if self._match(T.IDENT):
            if self._match(T.LPAREN):
                args = self._arguments(T.RPAREN)
                self._expect(T.RPAREN, f"')' to close the brackets after '{token.value}'")
                return ast.Call(token.value, args, token.line)
            return ast.Name(token.value, token.line)
        if self._match(T.LPAREN):
            node = self._expression()
            self._expect(T.RPAREN, "')' to close the bracket")
            return node
        raise KinemaSyntaxError(f"expected a value, but found {describe(token)}", token.line, token.column)


def parse(source):
    """Convenience function: turn source text straight into a syntax tree."""
    return Parser(tokenize(source)).parse()
