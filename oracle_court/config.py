from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
TASKS_DIR = ROOT / "tasks"
HARNESS_DIR = ROOT / "harness"
OUT_DIR = ROOT / "out"
DB_PATH = OUT_DIR / "ledger.db"
STATUS_PATH = OUT_DIR / "status.json"
JSON_PATH = OUT_DIR / "ledger.json"
REPORT_PATH = OUT_DIR / "report.html"

# Modules a candidate solution may import (checked statically AND at import time inside the sandbox).
ALLOWED_IMPORTS = {
    "__future__", "math", "re", "itertools", "functools", "collections", "decimal", "fractions",
    "typing", "dataclasses", "string", "operator", "heapq", "bisect", "enum", "copy",
}
# Dunder attributes that are harmless in solutions.
ALLOWED_DUNDERS = {
    "__init__", "__name__", "__eq__", "__lt__", "__le__", "__gt__", "__ge__", "__hash__", "__repr__",
    "__len__", "__iter__", "__next__", "__contains__", "__getitem__", "__post_init__", "__str__",
}

REQUIREMENTS = ["pytest>=8,<9", "hypothesis>=6.100,<7"]
DEFAULT_TIMEOUT = 90

ISOLATION_NOTE = (
    "Isolation is process-level only: a fresh temp dir, a clean virtualenv, a stripped environment, "
    "rlimits, a socket-blocking pytest plugin, an import guard and a static AST check. This is weaker "
    "than a container: code that gets past the static check shares the kernel, the user account and the "
    "filesystem with the host. Read AI-written code before it is approved."
)
