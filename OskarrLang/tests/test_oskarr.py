import os
import unittest

from oskarrlang.errors import OskarrError, Source
from oskarrlang.interpreter import Interpreter
from oskarrlang.parser import parse


def run(code):
    lines = []
    Interpreter(output=lines.append).run(parse(Source("test.oskrr", code)))
    return lines


class LanguageTests(unittest.TestCase):
    def test_math_and_precedence(self):
        self.assertEqual(run("print(2 + 3 * 4, -2 ** 2, 7 // 2)"), ["14 -4 3"])

    def test_functions_and_closures(self):
        code = ("func counter()\n let n = 0\n return func()\n  n += 1\n  return n\n end\nend\n"
                "let c = counter()\nc()\nprint(c())")
        self.assertEqual(run(code), ["2"])

    def test_collections_and_loops(self):
        code = 'let d = {"a": [1, 2]}\nfor x in d.a\n print(x)\nend\nprint(d, true == 1)'
        self.assertEqual(run(code), ["1", "2", '{"a": [1, 2]} false'])

    def test_tour_example(self):
        path = os.path.join(os.path.dirname(__file__), "..", "examples", "tour.oskrr")
        with open(path, encoding="utf-8") as handle:
            self.assertIn("5! = 120", run(handle.read()))

    def test_errors_point_at_the_mistake(self):
        cases = {
            'let a = "x': "Lexer Error",
            "if true\n print(1)": "Syntax Error",
            "let total = 1\nprint(totl)": "Did you mean 'total'",
            "print([1][5])": "out of range",
            'print("a" + 1)': "str(score)",
            "print(1 / 0)": "Division by zero",
            "func f()\n f()\nend\nf()": "Too many nested calls",
            "len(1, 2)": "Usage: len",
            "map([1], func(x)\n return x + nil\nend)": "Runtime Error",
        }
        for code, expected in cases.items():
            with self.subTest(code=code):
                with self.assertRaises(OskarrError) as caught:
                    run(code)
                report = caught.exception.format()
                self.assertIn(expected, report)
                self.assertIn("test.oskrr, line", report)
                self.assertIn("^", report)


if __name__ == "__main__":
    unittest.main()
