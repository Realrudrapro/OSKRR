"""Tree-walking evaluator."""
import difflib
import inspect
import sys

from . import ast_nodes as A
from .errors import Fail, OskarrError, RunError

MAX_DEPTH = 500
MAX_SIZE = 10_000_000


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class Env:
    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def find(self, name):
        env = self
        while env and name not in env.vars:
            env = env.parent
        return env

    def names(self):
        env = self
        while env:
            yield from env.vars
            env = env.parent


class Function:
    def __init__(self, node, env):
        self.name = node.name
        self.params = node.params
        self.body = node.body
        self.env = env


class Builtin:
    def __init__(self, name, fn, usage):
        self.name = name
        self.fn = fn
        self.usage = usage
        self.signature = inspect.signature(fn)


class Module:
    def __init__(self, name, members):
        self.name = name
        self.members = members


def type_name(value):
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dictionary"
    if isinstance(value, (Function, Builtin)):
        return "function"
    if isinstance(value, Module):
        return "module"
    return getattr(value, "type_name", "object")


def to_text(value, quote=False, seen=()):
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        if not quote:
            return value
        escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        return f'"{escaped}"'
    if isinstance(value, int):
        if value.bit_length() > 14000:
            return "<huge number>"
        return str(value)
    if isinstance(value, float):
        return str(value)
    if isinstance(value, (list, dict)):
        if id(value) in seen or len(seen) > 50:
            return "[...]" if isinstance(value, list) else "{...}"
        seen = (*seen, id(value))
        if isinstance(value, list):
            return "[" + ", ".join(to_text(v, True, seen) for v in value) + "]"
        pairs = (f"{to_text(k, True, seen)}: {to_text(v, True, seen)}" for k, v in value.items())
        return "{" + ", ".join(pairs) + "}"
    if isinstance(value, (Function, Builtin)):
        return f"<func {value.name}>"
    if isinstance(value, Module):
        return f"<module {value.name}>"
    return str(value)


def truthy(value):
    return not (value is None or value is False or value == 0 and type(value) in (int, float)
                or isinstance(value, (str, list, dict)) and not value)


def equals(a, b):
    # Unlike Python, true is not equal to 1.
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def suggest(name, options):
    close = difflib.get_close_matches(name, list(options), 1)
    return f"Did you mean '{close[0]}'? " if close else ""


class Interpreter:
    def __init__(self, output=print, ask=input):
        from .stdlib import install

        sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))
        self.output = output
        self.ask = ask
        self.depth = 0
        self.call_pos = None  # where the running built-in was called
        self.globals = Env()
        install(self)

    def run(self, statements):
        """Run top-level statements; return the last expression's value."""
        result = None
        for node in statements:
            try:
                if isinstance(node, A.ExprStmt):
                    result = self.eval(node.expr, self.globals)
                else:
                    result = None
                    self.execute(node, self.globals)
            except RecursionError:
                raise RunError("The program recursed too deeply.", node.pos,
                               "Check that your recursion has a stopping condition.") from None
        return result

    def block(self, statements, env):
        for node in statements:
            self.execute(node, env)

    def execute(self, node, env):
        getattr(self, "exec_" + type(node).__name__)(node, env)

    def eval(self, node, env):
        return getattr(self, "eval_" + type(node).__name__)(node, env)

    # ----- statements -----
    def exec_ExprStmt(self, node, env):
        self.eval(node.expr, env)

    def exec_Let(self, node, env):
        if node.name in env.vars and env is not self.globals:
            raise RunError(f"'{node.name}' is already declared in this block.", node.pos,
                           f"Drop 'let' to change it: {node.name} = ...")
        env.vars[node.name] = self.eval(node.value, env)

    def exec_Assign(self, node, env):
        target = node.target
        if isinstance(target, A.Var):
            owner = env.find(target.name)
            if owner is None:
                raise RunError(f"'{target.name}' has not been declared.", target.pos,
                               suggest(target.name, env.names())
                               + f"Create it first with: let {target.name} = ...")
            value = self.eval(node.value, env)
            if node.op != "=":
                value = self.operate(node.op[0], owner.vars[target.name], value, node)
            owner.vars[target.name] = value
            return
        container = self.eval(target.target, env)
        if isinstance(target, A.Member):
            if not isinstance(container, dict):
                raise RunError(f"You can't set a field on a {type_name(container)}.",
                               target.pos, "Only dictionaries have fields you can set.")
            key = target.name
        else:
            key = self.eval(target.index, env)
        value = self.eval(node.value, env)
        if node.op != "=":
            value = self.operate(node.op[0], self.lookup(container, key, target), value, node)
        if isinstance(container, list):
            self.check_index(container, key, target)
        elif isinstance(container, dict):
            self.check_key(key, target)
        else:
            raise RunError(f"You can't change items inside a {type_name(container)}.",
                           target.pos, "Only lists and dictionaries can be changed.")
        container[key] = value

    def exec_If(self, node, env):
        for condition, body in node.branches:
            if truthy(self.eval(condition, env)):
                self.block(body, Env(env))
                return
        self.block(node.otherwise, Env(env))

    def exec_While(self, node, env):
        while truthy(self.eval(node.condition, env)):
            try:
                self.block(node.body, Env(env))
            except BreakSignal:
                break
            except ContinueSignal:
                pass

    def exec_For(self, node, env):
        value = self.eval(node.iterable, env)
        pairs = len(node.names) == 2
        if isinstance(value, dict):
            items = list(value.items()) if pairs else list(value)
        elif isinstance(value, (list, str, range)):
            items = enumerate(value) if pairs else value
        else:
            raise RunError(f"You can't loop over a {type_name(value)}.", node.iterable.pos,
                           "Loop over a list, string, dictionary or range(n).")
        for item in items:
            scope = Env(env)  # fresh scope, so closures remember their own item
            if pairs:
                scope.vars[node.names[0]], scope.vars[node.names[1]] = item
            else:
                scope.vars[node.names[0]] = item
            try:
                self.block(node.body, scope)
            except BreakSignal:
                break
            except ContinueSignal:
                pass

    def exec_Return(self, node, env):
        raise ReturnSignal(None if node.value is None else self.eval(node.value, env))

    def exec_Break(self, node, env):
        raise BreakSignal()

    def exec_Continue(self, node, env):
        raise ContinueSignal()

    # ----- expressions -----
    def eval_Literal(self, node, env):
        return node.value

    def eval_ListLit(self, node, env):
        return [self.eval(item, env) for item in node.items]

    def eval_DictLit(self, node, env):
        result = {}
        for key_node, value_node in node.pairs:
            key = self.eval(key_node, env)
            self.check_key(key, key_node)
            result[key] = self.eval(value_node, env)
        return result

    def eval_Var(self, node, env):
        owner = env.find(node.name)
        if owner is None:
            raise RunError(f"'{node.name}' is not defined.", node.pos,
                           suggest(node.name, env.names())
                           + f"Declare it first with: let {node.name} = ...")
        return owner.vars[node.name]

    def eval_FuncExpr(self, node, env):
        return Function(node, env)

    def eval_Unary(self, node, env):
        value = self.eval(node.operand, env)
        if node.op == "not":
            return not truthy(value)
        if not is_number(value):
            raise RunError(f"You can't negate a {type_name(value)}.", node.pos,
                           "Use '-' only on numbers. num(text) converts a string.")
        return -value

    def eval_Logical(self, node, env):
        left = self.eval(node.left, env)
        if truthy(left) == (node.op == "or"):
            return left
        return self.eval(node.right, env)

    def eval_Binary(self, node, env):
        return self.operate(node.op, self.eval(node.left, env), self.eval(node.right, env), node)

    def operate(self, op, a, b, node):
        def fail(message, hint):
            raise RunError(message, node.pos, hint)

        if op == "==":
            return equals(a, b)
        if op == "!=":
            return not equals(a, b)
        if op == "in":
            if isinstance(b, str) and isinstance(a, str):
                return a in b
            if isinstance(b, list):
                return any(equals(a, item) for item in b)
            if isinstance(b, dict):
                self.check_key(a, node)
                return a in b
            fail(f"Can't search for a {type_name(a)} in a {type_name(b)}.",
                 "Use 'in' with a list, dictionary, or two strings.")
        both_numbers = is_number(a) and is_number(b)
        both_text = isinstance(a, str) and isinstance(b, str)
        try:
            if op == "+":
                if both_numbers or both_text or isinstance(a, list) and isinstance(b, list):
                    if not both_numbers and len(a) + len(b) > MAX_SIZE:
                        fail("The result is too large.", "Work with smaller pieces.")
                    return a + b
            elif op == "*" and isinstance(a, (str, list)) and type(b) is int:
                if len(a) * max(b, 0) > MAX_SIZE:
                    fail("The result is too large.", "Repeat fewer times.")
                return a * b
            elif op in ("<", "<=", ">", ">="):
                if both_numbers or both_text:
                    return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]
            elif both_numbers:
                if op == "-":
                    return a - b
                if op == "*":
                    if type(a) is int and type(b) is int and a.bit_length() + b.bit_length() > 100_000:
                        fail("The number is too large.", "Use smaller numbers.")
                    return a * b
                if op == "/":
                    return a / b
                if op == "//":
                    return a // b
                if op == "%":
                    return a % b
                if op == "**":
                    if type(a) is int and type(b) is int and abs(a) > 1 and b * a.bit_length() > 100_000:
                        fail("The number is too large.", "Use a smaller exponent.")
                    result = a ** b
                    if isinstance(result, complex):
                        fail("The result is not a real number.", "Don't take roots of negatives.")
                    return result
        except ZeroDivisionError:
            fail("Division by zero.", "Check that the divisor isn't 0 first.")
        except OverflowError:
            fail("The number is too large.", "Use smaller numbers.")
        hint = "Both sides must be the same kind of value."
        if op == "+" and (isinstance(a, str) or isinstance(b, str)):
            hint = 'Convert to text first: "Score: " + str(score)'
        fail(f"Can't use '{op}' between a {type_name(a)} and a {type_name(b)}.", hint)

    def check_index(self, container, index, node):
        if type(index) is not int:
            raise RunError(f"An index must be a whole number, not {to_text(index, True)}.",
                           node.pos, "Indexes start at 0. int(x) makes a whole number.")
        if not -len(container) <= index < len(container):
            raise RunError(f"Index {index} is out of range (length {len(container)}).", node.pos,
                           "Indexes start at 0 and end at len(x) - 1.")

    def check_key(self, key, node):
        if not (isinstance(key, str) or is_number(key)):
            raise RunError(f"A {type_name(key)} can't be a dictionary key.", node.pos,
                           "Use a string or number as the key.")

    def lookup(self, container, key, node):
        if isinstance(container, (list, str)):
            self.check_index(container, key, node)
            return container[key]
        if isinstance(container, dict):
            self.check_key(key, node)
            if key not in container:
                raise RunError(f"Key {to_text(key, True)} does not exist.", node.pos,
                               suggest(str(key), map(str, container))
                               + "Check with has(dict, key) first.")
            return container[key]
        raise RunError(f"You can't index a {type_name(container)}.", node.pos,
                       "Use [..] on a list, string or dictionary.")

    def eval_Index(self, node, env):
        return self.lookup(self.eval(node.target, env), self.eval(node.index, env), node)

    def eval_Member(self, node, env):
        target = self.eval(node.target, env)
        if isinstance(target, Module):
            if node.name not in target.members:
                raise RunError(f"'{target.name}' has no command '{node.name}'.", node.pos,
                               suggest(node.name, target.members)
                               + "Available: " + ", ".join(sorted(target.members)))
            return target.members[node.name]
        if isinstance(target, dict):
            return self.lookup(target, node.name, node)
        raise RunError(f"A {type_name(target)} has no field '{node.name}'.", node.pos,
                       "Call built-ins like functions, for example upper(text).")

    def eval_Call(self, node, env):
        callee = self.eval(node.callee, env)
        args = [self.eval(arg, env) for arg in node.args]
        return self.call(callee, args, node.pos)

    def call(self, callee, args, pos):
        if isinstance(callee, Function):
            if len(args) != len(callee.params):
                raise RunError(f"{callee.name}() needs {len(callee.params)} argument(s) "
                               f"but got {len(args)}.", pos,
                               f"Its parameters are: ({', '.join(callee.params)})")
            if self.depth >= MAX_DEPTH:
                raise RunError(f"Too many nested calls (over {MAX_DEPTH}).", pos,
                               "Check that your recursion has a stopping condition.")
            scope = Env(callee.env)
            scope.vars.update(zip(callee.params, args))
            self.depth += 1
            try:
                self.block(callee.body, scope)
            except ReturnSignal as signal:
                return signal.value
            finally:
                self.depth -= 1
            return None
        if isinstance(callee, Builtin):
            try:
                callee.signature.bind(*args)
            except TypeError:
                raise RunError(f"Wrong number of arguments for {callee.name}().", pos,
                               "Usage: " + callee.usage) from None
            self.call_pos = pos
            try:
                return callee.fn(*args)
            except Fail as error:
                raise RunError(error.message, pos, error.hint or "Usage: " + callee.usage) from None
            except (OskarrError, RecursionError):
                raise
            except Exception as error:
                raise RunError(f"{callee.name}() failed: {error}", pos,
                               "Usage: " + callee.usage) from None
        raise RunError(f"A {type_name(callee)} is not a function.", pos,
                       "Only functions can be called with ( ).")
