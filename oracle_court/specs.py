"""Structured spec parsing + the small per-task store (regressions, clarifications).

A spec is one markdown file of numbered rules (R1, R2, ...) with executable examples and edge cases.
Instructions for solvers, hidden tests and the oracle check all derive from / are checked against it.
"""
from __future__ import annotations

import ast
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from .config import TASKS_DIR

RULE_RE = re.compile(r"^R(?P<id>\d+)[.:]\s+(?P<text>.+)$")
EXAMPLE_RE = re.compile(
    r"^-\s+`(?P<call>.+?)`\s+(?P<op>==|raises)\s+`(?P<exp>.+?)`(?:\s+\(R(?P<rule>\d+)\))?\s*$"
)


@dataclass
class Example:
    call: str
    op: str  # "==" or "raises"
    expected: str  # repr of expected value, or exception class name
    rule: int | None
    args: str  # repr of the positional-argument tuple
    kind: str = "example"  # example | edge | clarification


@dataclass
class Spec:
    task: str
    title: str
    func: str
    signature: str
    rules: list[tuple[int, str]]
    examples: list[Example]
    text: str
    clarifications: list[dict] = field(default_factory=list)

    @property
    def rule_ids(self) -> list[int]:
        return [r for r, _ in self.rules]

    def instructions(self) -> str:
        """Exactly what a blind solver gets: the spec file plus any logged clarifications."""
        out = self.text.rstrip() + "\n"
        if self.clarifications:
            out += "\n## Clarifications\n"
            for c in self.clarifications:
                out += f"- `{c['call']}` {c['op']} `{c['expected']}` (R{c['rule']})\n"
        return out


def task_dir(task: str) -> Path:
    return TASKS_DIR / task


def discover_tasks() -> list[str]:
    return sorted(p.name for p in TASKS_DIR.iterdir() if (p / "spec.md").exists())


def _parse_example(line: str, func: str, kind: str) -> Example | None:
    m = EXAMPLE_RE.match(line.strip())
    if not m:
        return None
    node = ast.parse(m["call"], mode="eval").body
    if not isinstance(node, ast.Call) or getattr(node.func, "id", None) != func or node.keywords:
        raise ValueError(f"bad example call: {m['call']}")
    args = tuple(ast.literal_eval(a) for a in node.args)
    if m["op"] == "==":
        expected = repr(ast.literal_eval(m["exp"]))
    else:
        expected = m["exp"].strip()
    rule = int(m["rule"]) if m["rule"] else None
    return Example(m["call"], m["op"], expected, rule, repr(args), kind)


def load_spec(task: str) -> Spec:
    path = task_dir(task) / "spec.md"
    text = path.read_text()
    title, signature, func = task, "", ""
    rules: list[tuple[int, str]] = []
    section = ""
    raw_examples: list[tuple[str, str]] = []
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            section = line[3:].strip().lower()
        elif line.startswith("Signature:"):
            signature = line.split("`")[1]
            func = signature.split("(")[0].strip()
        elif section == "rules":
            m = RULE_RE.match(line.strip())
            if m:
                rules.append((int(m["id"]), m["text"].strip()))
            elif line.startswith((" ", "\t")) and rules and line.strip():
                rules[-1] = (rules[-1][0], rules[-1][1] + " " + line.strip())
        elif section in ("examples", "edge cases") and line.strip().startswith("-"):
            raw_examples.append((section, line))
    examples = []
    for section, line in raw_examples:
        ex = _parse_example(line, func, "edge" if section == "edge cases" else "example")
        if ex:
            examples.append(ex)
    spec = Spec(task, title, func, signature, rules, examples, text)
    spec.clarifications = load_json(task, "clarifications.json")
    for c in spec.clarifications:
        examples.append(Example(c["call"], c["op"], c["expected"], c["rule"], c["args"], "clarification"))
    return spec


def load_json(task: str, name: str) -> list[dict]:
    p = task_dir(task) / name
    return json.loads(p.read_text()) if p.exists() else []


def save_json(task: str, name: str, data: list[dict]) -> None:
    p = task_dir(task) / name
    if data:
        p.write_text(json.dumps(data, indent=2) + "\n")
    elif p.exists():
        p.unlink()


def add_regression(task: str, rule: int | None, args: str, note: str) -> bool:
    items = load_json(task, "regressions.json")
    if any(i["args"] == args for i in items):
        return False
    items.append({"rule": rule or 0, "args": args, "note": note, "added_at": time.strftime("%Y-%m-%d %H:%M:%S")})
    save_json(task, "regressions.json", items)
    return True


def remove_regression(task: str, args: str) -> None:
    items = [i for i in load_json(task, "regressions.json") if i["args"] != args]
    save_json(task, "regressions.json", items)


def add_clarification(task: str, spec: Spec, rule: int, args: str, op: str, expected: str, note: str) -> bool:
    items = load_json(task, "clarifications.json")
    if any(i["args"] == args for i in items):
        return False
    tup = ast.literal_eval(args)
    call = f"{spec.func}(" + ", ".join(repr(a) for a in tup) + ")"
    items.append({
        "rule": rule, "call": call, "args": args, "op": op, "expected": expected, "note": note,
        "added_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    })
    save_json(task, "clarifications.json", items)
    return True


def build_meta(spec: Spec, regressions: list[dict]) -> dict:
    return {
        "func": spec.func,
        "rules": spec.rule_ids,
        "examples": [
            {"rule": e.rule or 0, "args": e.args, "op": e.op, "expected": e.expected, "kind": e.kind}
            for e in spec.examples
        ],
        "regressions": [{"rule": r["rule"], "args": r["args"]} for r in regressions],
    }
