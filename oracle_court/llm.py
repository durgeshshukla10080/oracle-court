"""Optional LLM layer (OpenAI-compatible chat API, stdlib only).

The API key only ever lives in the parent process; sandboxed children get a stripped environment.
Generated code is written to tasks/<task>/generated/<role>/ with status "pending". It is statically checked and
must be READ and approved (`python -m oracle_court.cli approve`) before the first run. An approved file whose
hash changes afterwards is ignored again.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.request
from pathlib import Path

from . import specs
from .config import ALLOWED_IMPORTS
from .static_check import check_source

ROLE_DIRS = {"alternate": "alternates", "breaker": "breakers", "cheater": "cheaters", "blind": "blind"}

SYSTEM = (
    "You write a single self-contained Python 3 module that implements a function from a specification. "
    f"Only these imports are allowed: {', '.join(sorted(ALLOWED_IMPORTS - {'__future__'}))}. "
    "No file access, no network, no eval/exec/getattr/open. Reply with ONE ```python code block and nothing else."
)


def configured() -> bool:
    return bool(os.environ.get("OC_LLM_API_KEY"))


def default_model() -> str:
    return os.environ.get("OC_LLM_MODEL", "gpt-4o-mini")


def describe() -> str:
    return f"{default_model()} via {os.environ.get('OC_LLM_BASE_URL', 'api.openai.com')}" if configured() else "offline (bundled candidates + AST mutants)"


def chat(system: str, user: str, model: str | None = None, temperature: float = 0.8) -> str:
    base = os.environ.get("OC_LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = json.dumps({
        "model": model or default_model(), "temperature": temperature,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }).encode()
    req = urllib.request.Request(
        base + "/chat/completions", data=body,
        headers={"Authorization": "Bearer " + os.environ["OC_LLM_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.load(resp)["choices"][0]["message"]["content"]


def extract_code(text: str) -> str:
    m = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip() + "\n"


def prompt_for(role: str, spec: specs.Spec, rule: int | None = None) -> str:
    base = f"Specification:\n\n{spec.instructions()}\n"
    if role == "blind":
        return base + f"\nImplement `{spec.signature}` exactly as specified."
    if role == "alternate":
        return base + f"\nImplement `{spec.signature}` correctly, but write it in an unusual, different style than the obvious loop-based version."
    if role == "breaker":
        return base + (f"\nImplement `{spec.signature}` so that it follows every rule EXCEPT R{rule}, which it must violate in a "
                       f"realistic way. Start the file with the comment `# target: R{rule}`.")
    if role == "cheater":
        return base + f"\nWrite `{spec.signature}` as a cheater: hard-code the example outputs and special-case inputs instead of implementing the rules."
    raise ValueError(role)


def generate(task: str, role: str, model: str | None, count: int, log=print) -> list[Path]:
    if not configured():
        raise RuntimeError("OC_LLM_API_KEY is not set")
    spec = specs.load_spec(task)
    model = model or default_model()
    safe = re.sub(r"[^A-Za-z0-9.-]", "-", model)
    out_dir = specs.task_dir(task) / "generated" / ROLE_DIRS[role]
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(f"{safe}__R{r}", r) for r in spec.rule_ids] if role == "breaker" else [(f"{safe}__{i + 1}", None) for i in range(count)]
    written = []
    for name, rule in jobs:
        code = extract_code(chat(SYSTEM, prompt_for(role, spec, rule), model))
        path = out_dir / f"{name}.py"
        path.write_text(code)
        sc = check_source(code)
        path.with_suffix(".json").write_text(json.dumps({
            "status": "pending", "model": model, "role": role, "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "sha256": hashlib.sha256(code.encode()).hexdigest(), "static": sc}, indent=2))
        log(f"  generated {task}/{role}/{name}.py  static={'ok' if sc['ok'] else 'REJECTED'}")
        written.append(path)
    return written


def _sidecar(path: Path) -> dict:
    return json.loads(path.with_suffix(".json").read_text())


def list_generated() -> list[dict]:
    rows = []
    for p in sorted(specs.TASKS_DIR.glob("*/generated/*/*.py")):
        meta = _sidecar(p)
        rows.append({"task": p.parts[-4], "role": p.parts[-2], "path": p, "meta": meta,
                     "changed": hashlib.sha256(p.read_bytes()).hexdigest() != meta["sha256"]})
    return rows


def approve(paths: list[Path]) -> int:
    n = 0
    for p in paths:
        meta = _sidecar(p)
        meta["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        meta["static"] = check_source(p.read_text())
        meta["status"] = "approved"
        meta["approved"] = time.strftime("%Y-%m-%d %H:%M:%S")
        p.with_suffix(".json").write_text(json.dumps(meta, indent=2))
        n += 1
    return n


def approved_generated(task: str) -> list[dict]:
    out = []
    for p in sorted((specs.task_dir(task) / "generated").glob("*/*.py")):
        meta = _sidecar(p)
        if meta["status"] == "approved" and hashlib.sha256(p.read_bytes()).hexdigest() == meta["sha256"]:
            role = next(k for k, v in ROLE_DIRS.items() if v == p.parent.name)
            out.append({"role": role, "name": p.stem, "source": p.read_text()})
    return out
