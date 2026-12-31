"""Recursive-descent parser: tokens -> AST."""
from . import ast_nodes as A
from .errors import ParseError
from .lexer import tokenize

ASSIGN_OPS = ("=", "+=", "-=", "*=", "/=")
MAX_NESTING = 100


class Parser:
    def __init__(self, source):
        self.tokens = tokenize(source)
        self.i = 0
        self.loop_depth = 0
        self.func_depth = 0
        self.nesting = 0

    # ----- token helpers -----
    @property
    def cur(self):
        return self.tokens[self.i]

    def advance(self):
        token = self.cur
        if token.kind != "EOF":
            self.i += 1
        return token

    def match(self, *kinds):
        return self.advance() if self.cur.kind in kinds else None

    def error(self, message, hint="", token=None):
        token = token or self.cur
        raise ParseError(message, token.pos, hint, incomplete=token.kind == "EOF")

    def expect(self, kind, hint=""):
        if self.cur.kind != kind:
            wanted = "a name" if kind == "NAME" else f"'{kind}'"
            self.error(f"Expected {wanted} but found {self.describe(self.cur)}.", hint)
        return self.advance()

    @staticmethod
    def describe(token):
        if token.kind == "EOF":
            return "the end of the file"
        if token.kind == "NEWLINE":
            return "the end of the line"
        if token.kind == "STRING":
            return "a string"
        return f"'{token.value}'"

    def skip_newlines(self):
        while self.cur.kind in ("NEWLINE", ";"):
            self.advance()

    # ----- statements -----
    def parse(self):
        return self.block(("EOF",))

    def block(self, stops):
        statements = []
        self.skip_newlines()
        while self.cur.kind not in stops:
            if self.cur.kind == "EOF":
                self.error("A block was never closed.", "Add 'end' to close it.")
            if self.cur.kind in ("end", "else", "elif"):
                self.error(f"'{self.cur.value}' has no matching block.",
                           "Remove it, or check the 'if', 'while', 'for' or 'func' above.")
            statements.append(self.statement())
            if self.cur.kind not in ("NEWLINE", ";", "EOF") and self.cur.kind not in stops:
                self.error(f"Unexpected {self.describe(self.cur)} after a statement.",
                           "Put each statement on its own line. OskarrLang blocks use "
                           "'end', not 'then', ':' or braces.")
            self.skip_newlines()
        return statements

    def body(self, stops=("end",)):
        if self.cur.kind not in ("NEWLINE", ";", "EOF"):
            self.error("Expected a new line before the block.",
                       "Start the block on the next line and finish it with 'end'.")
        self.enter()
        statements = self.block(stops)
        self.nesting -= 1
        return statements

    def enter(self):
        self.nesting += 1
        if self.nesting > MAX_NESTING:
            self.error("The code is nested too deeply.", "Move some of it into functions.")

    def statement(self):
        token = self.cur
        kind = token.kind
        if kind == "let":
            self.advance()
            name = self.expect("NAME", "Write: let score = 0").value
            self.expect("=", f"Give the variable a value: let {name} = 0")
            self.skip_newlines()
            return A.Let(token.pos, name, self.expression())
        if kind == "if":
            return self.if_statement()
        if kind == "while":
            self.advance()
            condition = self.expression()
            body = self.loop_body()
            self.expect("end", "Close the 'while' loop with 'end'.")
            return A.While(token.pos, condition, body)
        if kind == "for":
            self.advance()
            names = [self.expect("NAME", "Write: for item in items").value]
            if self.match(","):
                names.append(self.expect("NAME").value)
            self.expect("in", "Write: for item in items")
            iterable = self.expression()
            body = self.loop_body()
            self.expect("end", "Close the 'for' loop with 'end'.")
            return A.For(token.pos, names, iterable, body)
        if kind == "func" and self.tokens[self.i + 1].kind == "NAME":
            self.advance()
            name = self.advance().value
            return A.Let(token.pos, name, self.function(token, name))
        if kind == "return":
            if not self.func_depth:
                self.error("'return' is only allowed inside a function.", "Remove it.")
            self.advance()
            value = None
            if self.cur.kind not in ("NEWLINE", ";", "EOF", "end", "else", "elif"):
                value = self.expression()
            return A.Return(token.pos, value)
        if kind in ("break", "continue"):
            if not self.loop_depth:
                self.error(f"'{kind}' is only allowed inside a loop.", "Remove it.")
            self.advance()
            return (A.Break if kind == "break" else A.Continue)(token.pos)

        expr = self.expression()
        if self.cur.kind in ASSIGN_OPS:
            op = self.advance()
            if not isinstance(expr, (A.Var, A.Index, A.Member)):
                self.error("You can't assign to this.",
                           "The left side must be a name, list[index] or dict[key]. "
                           "To compare, use ==.", op)
            self.skip_newlines()
            return A.Assign(op.pos, expr, op.value, self.expression())
        return A.ExprStmt(token.pos, expr)

    def loop_body(self):
        self.loop_depth += 1
        statements = self.body()
        self.loop_depth -= 1
        return statements

    def if_statement(self):
        token = self.advance()
        branches = []
        otherwise = []
        while True:
            condition = self.expression()
            branches.append((condition, self.body(("end", "else", "elif"))))
            if not self.match("elif"):
                break
        if self.match("else"):
            if self.cur.kind == "if":
                self.error("'else if' is not supported.", "Use 'elif' instead.")
            otherwise = self.body()
        self.expect("end", "Close the 'if' with 'end'.")
        return A.If(token.pos, branches, otherwise)

    def function(self, token, name):
        self.expect("(", "Write: func greet(name)")
        params = []
        self.skip_newlines()
        while self.cur.kind != ")":
            param = self.expect("NAME", "Parameters are names separated by commas.")
            if param.value in params:
                self.error(f"Parameter '{param.value}' is repeated.", "Rename one.", param)
            params.append(param.value)
            self.skip_newlines()
            if not self.match(","):
                break
            self.skip_newlines()
        self.expect(")", "Close the parameter list with ')'.")
        outer_loops, self.loop_depth = self.loop_depth, 0
        self.func_depth += 1
        body = self.body()
        self.func_depth -= 1
        self.loop_depth = outer_loops
        self.expect("end", "Close the function with 'end'.")
        return A.FuncExpr(token.pos, name, params, body)

    # ----- expressions -----
    def expression(self):
        self.enter()
        node = self.logical_or()
        self.nesting -= 1
        return node

    def binary_level(self, ops, next_level, node_type=A.Binary):
        node = next_level()
        count = 0
        while self.cur.kind in ops:
            token = self.advance()
            self.skip_newlines()
            node = node_type(token.pos, token.kind, node, next_level())
            count += 1
            if count > 300:
                self.error("This expression is too long.", "Split it into several lines.")
        return node

    def logical_or(self):
        return self.binary_level(("or",), self.logical_and, A.Logical)

    def logical_and(self):
        return self.binary_level(("and",), self.logical_not, A.Logical)

    def logical_not(self):
        token = self.match("not")
        if token:
            self.enter()
            operand = self.logical_not()
            self.nesting -= 1
            return A.Unary(token.pos, "not", operand)
        return self.comparison()

    def comparison(self):
        return self.binary_level(("==", "!=", "<", "<=", ">", ">=", "in"), self.additive)

    def additive(self):
        return self.binary_level(("+", "-"), self.term)

    def term(self):
        return self.binary_level(("*", "/", "//", "%"), self.unary)

    def unary(self):
        token = self.match("-")
        if token:
            self.enter()
            operand = self.unary()
            self.nesting -= 1
            return A.Unary(token.pos, "-", operand)
        node = self.postfix()
        token = self.match("**")
        if token:
            self.enter()
            node = A.Binary(token.pos, "**", node, self.unary())
            self.nesting -= 1
        return node

    def postfix(self):
        node = self.primary()
        count = 0
        while self.cur.kind in ("(", "[", "."):
            count += 1
            if count > 300:
                self.error("This chain is too long.", "Split it into several lines.")
            token = self.advance()
            if token.kind == "(":
                node = A.Call(node.pos, node, self.items(")"))
            elif token.kind == "[":
                self.skip_newlines()
                index = self.expression()
                self.skip_newlines()
                self.expect("]", "Close the index with ']'.")
                node = A.Index(token.pos, node, index)
            else:
                name = self.expect("NAME", "Write a name after the dot, e.g. gui.window")
                node = A.Member(name.pos, node, name.value)
        return node

    def items(self, closer):
        items = []
        self.skip_newlines()
        while self.cur.kind != closer:
            items.append(self.expression())
            self.skip_newlines()
            if not self.match(","):
                break
            self.skip_newlines()
        self.expect(closer, f"Separate items with ',' and close with '{closer}'.")
        return items

    def primary(self):
        token = self.cur
        kind = token.kind
        if kind in ("NUMBER", "STRING"):
            self.advance()
            return A.Literal(token.pos, token.value)
        if kind in ("true", "false", "nil"):
            self.advance()
            return A.Literal(token.pos, {"true": True, "false": False, "nil": None}[kind])
        if kind == "NAME":
            self.advance()
            return A.Var(token.pos, token.value)
        if kind == "func":
            self.advance()
            return self.function(token, "anonymous")
        if kind == "(":
            self.advance()
            self.skip_newlines()
            node = self.expression()
            self.skip_newlines()
            self.expect(")", "Every '(' needs a matching ')'.")
            return node
        if kind == "[":
            self.advance()
            return A.ListLit(token.pos, self.items("]"))
        if kind == "{":
            self.advance()
            pairs = []
            self.skip_newlines()
            while self.cur.kind != "}":
                key = self.expression()
                self.skip_newlines()
                self.expect(":", 'Write dictionaries as {"name": "Ada"}')
                self.skip_newlines()
                pairs.append((key, self.expression()))
                self.skip_newlines()
                if not self.match(","):
                    break
                self.skip_newlines()
            self.expect("}", "Close the dictionary with '}'.")
            return A.DictLit(token.pos, pairs)
        self.error(f"Expected a value but found {self.describe(token)}.",
                   "Put a number, string, name or (expression) here.")


def parse(source):
    return Parser(source).parse()
