"""Static AST gate. Every candidate (especially AI-written ones) passes through this before it is ever executed."""
from __future__ import annotations

import ast
import re

from .config import ALLOWED_DUNDERS, ALLOWED_IMPORTS

BANNED_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals", "locals", "vars",
    "getattr", "setattr", "delattr", "exit", "quit", "help", "memoryview", "__builtins__", "__file__",
    "__loader__", "__spec__",
}
PATHLIKE = re.compile(r"(^/.|^~|\.\./|^\./|://|^[A-Za-z]:\\)")


def check_source(src: str) -> dict:
    findings: list[str] = []
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return {"ok": False, "findings": [f"syntax error: {exc.msg} (line {exc.lineno})"]}
    for node in ast.walk(tree):
        line = getattr(node, "lineno", "?")
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in ALLOWED_IMPORTS:
                    findings.append(f"line {line}: import of '{alias.name}' is not allowed")
        elif isinstance(node, ast.ImportFrom):
            top = (node.module or "").split(".")[0]
            if node.level or top not in ALLOWED_IMPORTS:
                findings.append(f"line {line}: import from '{'.' * node.level}{node.module or ''}' is not allowed")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            findings.append(f"line {line}: use of '{node.id}' is not allowed")
        elif isinstance(node, ast.Attribute):
            a = node.attr
            if a.startswith("__") and a.endswith("__") and a not in ALLOWED_DUNDERS:
                findings.append(f"line {line}: access to dunder attribute '{a}' is not allowed")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if PATHLIKE.search(node.value):
                findings.append(f"line {line}: string looks like a path/URL outside the task folder: {node.value[:40]!r}")
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            findings.append(f"line {line}: global/nonlocal state is not allowed")
    return {"ok": not findings, "findings": findings}
