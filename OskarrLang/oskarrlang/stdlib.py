"""Built-in functions: console, conversion, math, text, lists, dictionaries, files."""
import functools
import math
import random
import time

from .errors import Fail
from .gui import create_gui
from .interpreter import (MAX_SIZE, Builtin, equals, is_number, to_text, truthy,
                          type_name)


def need(value, kind):
    if type_name(value) != kind:
        raise Fail(f"Expected a {kind} but got a {type_name(value)}.")
    return value


def whole(value):
    if type(value) is not int:
        raise Fail(f"Expected a whole number but got {to_text(value, True)}.")
    return value


def install(interp):
    def builtin(usage, fn):
        name = usage.split("(")[0]
        interp.globals.vars[name] = Builtin(name, fn, usage)

    # ----- console and conversion -----
    def show(*values):
        interp.output(" ".join(to_text(v) for v in values))

    def ask(prompt=""):
        try:
            return interp.ask(to_text(prompt))
        except EOFError:
            raise Fail("No more input is available.", "Run the script in a terminal.") from None

    def num(value):
        if is_number(value):
            return value
        text = need(value, "string").strip()
        try:
            return int(text)
        except ValueError:
            pass
        try:
            result = float(text)
        except ValueError:
            result = math.nan
        if not math.isfinite(result):
            raise Fail(f"{to_text(value, True)} is not a number.", "Check the text first with is_number().")
        return result

    def can_be_number(value):
        try:
            num(value)
            return True
        except Fail:
            return False

    builtin("print(a, b, ...)", show)
    builtin("ask(prompt)", ask)
    builtin("str(value)", to_text)
    builtin("num(text)", num)
    builtin("int(value)", lambda v: int(num(v)))
    builtin("bool(value)", truthy)
    builtin("type(value)", type_name)
    builtin("is_number(value)", can_be_number)

    # ----- math -----
    def numbers(args):
        items = args[0] if len(args) == 1 and isinstance(args[0], list) else list(args)
        if not items or not all(is_number(x) for x in items):
            raise Fail("Expected at least one number, and only numbers.")
        return items

    def number_fn(name, fn):
        builtin(f"{name}(x)", lambda x: fn(need(x, "number")))

    number_fn("abs", abs)
    number_fn("floor", math.floor)
    number_fn("ceil", math.ceil)
    number_fn("sqrt", math.sqrt)
    number_fn("sin", math.sin)
    number_fn("cos", math.cos)
    builtin("round(x, digits)", lambda x, d=0: round(need(x, "number"), whole(d)) if d else round(need(x, "number")))
    builtin("min(a, b, ...)", lambda *a: min(numbers(a)))
    builtin("max(a, b, ...)", lambda *a: max(numbers(a)))
    builtin("sum(list)", lambda items: sum(numbers((need(items, "list"),))) if items else 0)
    builtin("random()", lambda: random.random())
    builtin("randint(low, high)", lambda a, b: random.randint(whole(a), whole(b)))
    builtin("choice(list)", lambda items: random.choice(need(items, "list")))
    interp.globals.vars["pi"] = math.pi

    # ----- text -----
    def text_fn(usage, fn):
        def checked(*args):
            for arg in args:
                need(arg, "string")
            return fn(*args)

        builtin(usage, functools.wraps(fn)(checked))

    text_fn("upper(text)", lambda s: s.upper())
    text_fn("lower(text)", lambda s: s.lower())
    text_fn("trim(text)", lambda s: s.strip())
    text_fn("split(text, separator)", lambda s, sep=None: s.split(sep))
    text_fn("replace(text, old, new)", lambda s, old, new: s.replace(old, new))
    text_fn("starts_with(text, prefix)", lambda s, p: s.startswith(p))
    text_fn("ends_with(text, suffix)", lambda s, p: s.endswith(p))
    builtin("join(list, separator)",
            lambda items, sep="": need(sep, "string").join(to_text(x) for x in need(items, "list")))

    # ----- lists and dictionaries -----
    def size(value):
        if not isinstance(value, (str, list, dict)):
            raise Fail(f"A {type_name(value)} has no length.")
        return len(value)

    def make_range(a, b=None, step=1):
        start, stop = (0, a) if b is None else (a, b)
        if whole(step) == 0:
            raise Fail("The step can't be 0.")
        return range(whole(start), whole(stop), step)

    def to_list(*args):
        values = make_range(*args)
        if len(values[: MAX_SIZE + 1]) > MAX_SIZE:
            raise Fail("That range is too large.")
        return list(values)

    def push(items, value):
        need(items, "list").append(value)
        return items

    def pop(items, index=-1):
        if not need(items, "list"):
            raise Fail("Can't pop from an empty list.", "Check len(list) > 0 first.")
        return items.pop(whole(index))

    def remove(container, item):
        if isinstance(container, dict):
            return container.pop(item, None)
        for i, value in enumerate(need(container, "list")):
            if equals(value, item):
                return container.pop(i)
        return None

    def find(container, item):
        if isinstance(container, str):
            return container.find(need(item, "string"))
        return next((i for i, v in enumerate(need(container, "list")) if equals(v, item)), -1)

    def part(value, start, end=None):
        if not isinstance(value, (str, list)):
            raise Fail("slice() works on strings and lists.")
        return value[whole(start): None if end is None else whole(end)]

    builtin("len(value)", size)
    builtin("range(start, stop, step)", to_list)
    builtin("push(list, value)", push)
    builtin("pop(list, index)", pop)
    builtin("insert(list, index, value)", lambda l, i, v: need(l, "list").insert(whole(i), v))
    builtin("remove(list_or_dict, item)", remove)
    builtin("find(list_or_text, item)", find)
    builtin("slice(value, start, end)", part)
    builtin("sort(list)", lambda items: sorted(need(items, "list")))
    builtin("reverse(value)", lambda v: v[::-1] if isinstance(v, str) else need(v, "list")[::-1])
    builtin("map(list, fn)", lambda items, fn: [interp.call(fn, [x], interp.call_pos) for x in need(items, "list")])
    builtin("filter(list, fn)",
            lambda items, fn: [x for x in need(items, "list") if truthy(interp.call(fn, [x], interp.call_pos))])
    builtin("keys(dict)", lambda d: list(need(d, "dictionary")))
    builtin("values(dict)", lambda d: list(need(d, "dictionary").values()))
    builtin("has(dict, key)", lambda d, k: k in need(d, "dictionary"))

    # ----- files and time -----
    def read_file(path):
        with open(need(path, "string"), encoding="utf-8") as handle:
            text = handle.read(MAX_SIZE + 1)
        if len(text) > MAX_SIZE:
            raise Fail("That file is too large.")
        return text

    def write_file(path, content):
        with open(need(path, "string"), "w", encoding="utf-8") as handle:
            handle.write(to_text(content))

    builtin("read_file(path)", read_file)
    builtin("write_file(path, content)", write_file)
    builtin("sleep(seconds)", lambda s: time.sleep(need(s, "number")))
    builtin("clock()", lambda: time.time())

    interp.gui = create_gui(interp)
    interp.globals.vars["gui"] = interp.gui.module
