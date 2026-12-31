"""Friendly error reporting shared by the lexer, parser and interpreter."""
from dataclasses import dataclass


class Source:
    """A piece of source code plus the name it should be reported under."""

    def __init__(self, name, text):
        self.name = name
        self.text = text
        self.lines = text.split("\n")


@dataclass(frozen=True)
class Pos:
    src: Source
    line: int
    col: int
    length: int = 1


class OskarrError(Exception):
    kind = "Error"

    def __init__(self, message, pos, hint="", incomplete=False):
        super().__init__(message)
        self.message = message
        self.pos = pos
        self.hint = hint
        # True when more input could fix the problem (used by the REPL).
        self.incomplete = incomplete

    def format(self):
        pos = self.pos
        lines = pos.src.lines
        text = lines[pos.line - 1].rstrip("\r") if 0 < pos.line <= len(lines) else ""
        number = str(pos.line)
        pad = " " * len(number)
        # Keep tabs in the margin so the caret lines up with the code above it.
        margin = "".join(c if c == "\t" else " " for c in text[: pos.col - 1])
        margin += " " * (pos.col - 1 - len(margin))
        out = [
            f"OskarrLang {self.kind}",
            f"  --> {pos.src.name}, line {pos.line}, column {pos.col}",
            f" {pad} |",
            f" {number} | {text}",
            f" {pad} | {margin}{'^' * max(1, pos.length)}",
            f"Problem: {self.message}",
        ]
        if self.hint:
            out.append(f"How to fix: {self.hint}")
        return "\n".join(out)


class LexError(OskarrError):
    kind = "Lexer Error"


class ParseError(OskarrError):
    kind = "Syntax Error"


class RunError(OskarrError):
    kind = "Runtime Error"


class Fail(Exception):
    """Raised by built-ins; the interpreter attaches the source position."""

    def __init__(self, message, hint=""):
        super().__init__(message)
        self.message = message
        self.hint = hint
