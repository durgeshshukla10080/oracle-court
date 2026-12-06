"""AST mutation engine.

The reference solution marks every functional line with a trailing `# R<k>` comment. Each mutant changes exactly
one AST node on a tagged line, so by construction it violates exactly one rule (R<k>). Untagged lines are never
mutated.
"""
from __future__ import annotations

import ast
import copy
import io
import random
import re
import tokenize
from dataclasses import dataclass

TAG = re.compile(r"#\s*R(\d+)\b")
CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq,
       ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In}
BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.FloorDiv: ast.Mult, ast.Mod: ast.FloorDiv}
ATTR = {"lower": "upper", "upper": "lower", "strip": "lstrip", "lstrip": "rstrip", "rstrip": "lstrip"}
FUNCS = {"min": "max", "max": "min", "any": "all", "all": "any"}


@dataclass
class Mutant:
    name: str
    rule: int
    description: str
    source: str


def line_tags(src: str) -> dict[int, int]:
    tags = {}
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            m = TAG.search(tok.string)
            if m:
                tags[tok.start[0]] = int(m.group(1))
    return tags


def _preorder(node):
    yield node
    for child in ast.iter_child_nodes(node):
        yield from _preorder(child)


def _variants(node) -> list[tuple[tuple, str]]:
    out: list[tuple[tuple, str]] = []
    if isinstance(node, ast.Compare):
        for j, op in enumerate(node.ops):
            if type(op) in CMP:
                out.append((("cmp", j), f"{type(op).__name__} -> {CMP[type(op)].__name__}"))
    elif isinstance(node, ast.BinOp) and type(node.op) in BIN:
        out.append((("bin",), f"{type(node.op).__name__} -> {BIN[type(node.op)].__name__}"))
    elif isinstance(node, ast.BoolOp):
        out.append((("bool",), "And <-> Or"))
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        out.append((("notdrop",), "remove `not`"))
    elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
        out.append((("flip",), f"{node.value} -> {not node.value}"))
    elif isinstance(node, ast.Constant) and isinstance(node.value, int):
        out.append((("const", 1), f"{node.value} -> {node.value + 1}"))
        out.append((("const", -1), f"{node.value} -> {node.value - 1}"))
    elif isinstance(node, (ast.If, ast.IfExp)):
        out.append((("negate",), "negate condition"))
    elif isinstance(node, ast.Name) and node.id in FUNCS:
        out.append((("func",), f"{node.id} -> {FUNCS[node.id]}"))
    elif isinstance(node, ast.Attribute) and node.attr in ATTR:
        out.append((("attr",), f".{node.attr} -> .{ATTR[node.attr]}"))
    return out


class _Apply(ast.NodeTransformer):
    def __init__(self, target: int, key: tuple):
        self.target, self.key, self.i, self.done = target, key, 0, False

    def visit(self, node):
        idx = self.i
        self.i += 1
        if self.done:
            return node
        if idx == self.target:
            self.done = True
            return self._mutate(node)
        return self.generic_visit(node)

    def _mutate(self, node):
        k = self.key
        if k[0] == "cmp":
            node.ops[k[1]] = CMP[type(node.ops[k[1]])]()
        elif k[0] == "bin":
            node.op = BIN[type(node.op)]()
        elif k[0] == "bool":
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        elif k[0] == "notdrop":
            return node.operand
        elif k[0] == "flip":
            node.value = not node.value
        elif k[0] == "const":
            node.value = node.value + k[1]
        elif k[0] == "negate":
            node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
        elif k[0] == "func":
            node.id = FUNCS[node.id]
        elif k[0] == "attr":
            node.attr = ATTR[node.attr]
        return node


def generate_mutants(source: str, max_mutants: int = 40, seed: int = 0) -> tuple[list[Mutant], int]:
    """Return (mutants, number_of_untagged_sites_skipped)."""
    tags = line_tags(source)
    tree = ast.parse(source)
    base = ast.unparse(tree)
    sites, skipped = [], 0
    for idx, node in enumerate(_preorder(tree)):
        for key, desc in _variants(node):
            rule = tags.get(getattr(node, "lineno", -1))
            if rule is None:
                skipped += 1
            else:
                sites.append((idx, key, desc, rule, node.lineno))
    by_rule: dict[int, list] = {}
    rng = random.Random(seed)
    for s in sites:
        by_rule.setdefault(s[3], []).append(s)
    for lst in by_rule.values():
        rng.shuffle(lst)
    order = []
    while any(by_rule.values()):
        for r in sorted(by_rule):
            if by_rule[r]:
                order.append(by_rule[r].pop())
    mutants, seen = [], {base}
    for idx, key, desc, rule, line in order:
        if len(mutants) >= max_mutants:
            break
        t = copy.deepcopy(tree)
        t = _Apply(idx, key).visit(t)
        ast.fix_missing_locations(t)
        text = ast.unparse(t)
        if text in seen:
            continue
        seen.add(text)
        mutants.append(Mutant(f"mut{len(mutants) + 1:02d}_R{rule}_L{line}", rule, f"line {line}: {desc}", f"# target: R{rule}\n" + text + "\n"))
    return mutants, skipped
