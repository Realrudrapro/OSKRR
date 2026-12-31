"""Abstract syntax tree node types."""
from dataclasses import dataclass

from .errors import Pos


@dataclass
class Node:
    pos: Pos


@dataclass
class Literal(Node):
    value: object


@dataclass
class ListLit(Node):
    items: list


@dataclass
class DictLit(Node):
    pairs: list


@dataclass
class Var(Node):
    name: str


@dataclass
class Unary(Node):
    op: str
    operand: Node


@dataclass
class Binary(Node):
    op: str
    left: Node
    right: Node


@dataclass
class Logical(Node):
    op: str
    left: Node
    right: Node


@dataclass
class Call(Node):
    callee: Node
    args: list


@dataclass
class Index(Node):
    target: Node
    index: Node


@dataclass
class Member(Node):
    target: Node
    name: str


@dataclass
class FuncExpr(Node):
    name: str
    params: list
    body: list


@dataclass
class Let(Node):
    name: str
    value: Node


@dataclass
class Assign(Node):
    target: Node
    op: str
    value: Node


@dataclass
class ExprStmt(Node):
    expr: Node


@dataclass
class If(Node):
    branches: list
    otherwise: list


@dataclass
class While(Node):
    condition: Node
    body: list


@dataclass
class For(Node):
    names: list
    iterable: Node
    body: list


@dataclass
class Return(Node):
    value: object


@dataclass
class Break(Node):
    pass


@dataclass
class Continue(Node):
    pass
