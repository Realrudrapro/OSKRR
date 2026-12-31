"""Turns source text into a list of tokens."""
from dataclasses import dataclass

from .errors import LexError, Pos

KEYWORDS = {
    "let", "if", "elif", "else", "end", "while", "for", "in", "func", "return",
    "break", "continue", "and", "or", "not", "true", "false", "nil",
}
# Longest operators first so that "**" wins over "*".
OPERATORS = [
    "**", "//", "==", "!=", "<=", ">=", "+=", "-=", "*=", "/=",
    "+", "-", "*", "/", "%", "=", "<", ">", "(", ")", "[", "]", "{", "}",
    ",", ":", ".", ";",
]
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}
DIGITS = "0123456789"


@dataclass
class Token:
    kind: str
    value: object
    pos: Pos


def tokenize(source):
    text = source.text
    tokens = []
    i, line, start = 0, 1, 0
    size = len(text)

    def pos(at, length=1):
        return Pos(source, line, at - start + 1, length)

    while i < size:
        c = text[i]
        if c in " \t\r":
            i += 1
        elif c == "#":
            while i < size and text[i] != "\n":
                i += 1
        elif c == "\n":
            tokens.append(Token("NEWLINE", None, pos(i)))
            i += 1
            line += 1
            start = i
        elif c in DIGITS:
            j = i
            while j < size and text[j] in DIGITS:
                j += 1
            is_float = j + 1 < size and text[j] == "." and text[j + 1] in DIGITS
            if is_float:
                j += 1
                while j < size and text[j] in DIGITS:
                    j += 1
            if j < size and (text[j].isalpha() or text[j] == "_"):
                raise LexError("A number runs straight into letters.", pos(i, j - i + 1),
                               "Add a space or operator, and start names with a letter.")
            raw = text[i:j]
            if len(raw) > 1000:
                raise LexError("This number is too long.", pos(i), "Use 1000 digits or fewer.")
            tokens.append(Token("NUMBER", float(raw) if is_float else int(raw), pos(i, j - i)))
            i = j
        elif c.isalpha() or c == "_":
            j = i
            while j < size and (text[j].isalnum() or text[j] == "_"):
                j += 1
            word = text[i:j]
            kind = word if word in KEYWORDS else "NAME"
            tokens.append(Token(kind, word, pos(i, j - i)))
            i = j
        elif c in "\"'":
            j = i + 1
            chars = []
            while j < size and text[j] not in (c, "\n"):
                if text[j] == "\\" and j + 1 < size and text[j + 1] != "\n":
                    if text[j + 1] not in ESCAPES:
                        raise LexError(f"Unknown escape '\\{text[j + 1]}'.", pos(j, 2),
                                       "Use \\n, \\t, \\\\ or a quote. For a backslash write \\\\.")
                    chars.append(ESCAPES[text[j + 1]])
                    j += 2
                else:
                    chars.append(text[j])
                    j += 1
            if j >= size or text[j] != c:
                raise LexError("This string is never closed.", pos(i),
                               f"Add a closing {c} before the end of the line.")
            tokens.append(Token("STRING", "".join(chars), pos(i, j - i + 1)))
            i = j + 1
        else:
            for op in OPERATORS:
                if text.startswith(op, i):
                    tokens.append(Token(op, op, pos(i, len(op))))
                    i += len(op)
                    break
            else:
                raise LexError(f"Unexpected character '{c}'.", pos(i),
                               "Remove it, or put it inside a string. Comments start with #.")
    tokens.append(Token("EOF", None, pos(i)))
    return tokens
