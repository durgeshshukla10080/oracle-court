"""pytest plugin injected into every sandbox run.

* blocks all network access by patching sockets
* import guard: the module named `solution` may only import allow-listed stdlib modules
  (so it cannot import the oracle, the strategies, or the harness itself)
* writes one JSON line per test result (rule attribution happens in the parent)
"""
import builtins
import json
import os
import socket

ALLOWED = set(filter(None, os.environ.get("OC_ALLOWED_IMPORTS", "").split(",")))
RESULTS = os.path.join(os.getcwd(), "oc_results.jsonl")


def _deny(*_a, **_k):
    raise RuntimeError("network access is blocked by the oracle-court harness")


for _name in ("connect", "connect_ex", "sendto", "bind"):
    setattr(socket.socket, _name, _deny)
socket.create_connection = _deny
socket.getaddrinfo = _deny
socket.gethostbyname = _deny
socket.gethostbyname_ex = _deny

_real_import = builtins.__import__


def _guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    if globals and globals.get("__name__") == "solution":
        if level != 0 or name.split(".")[0] not in ALLOWED:
            raise ImportError(f"import of '{name}' is blocked inside the sandbox")
    return _real_import(name, globals, locals, fromlist, level)


builtins.__import__ = _guarded_import


def _emit(row):
    with open(RESULTS, "a") as fh:
        fh.write(json.dumps(row) + "\n")
        fh.flush()


def pytest_collection_finish(session):
    _emit({"type": "collected", "n": len(session.items)})


def pytest_runtest_logreport(report):
    failed_setup = report.when == "setup" and report.outcome != "passed"
    if report.when == "call" or failed_setup:
        detail = ""
        if report.outcome == "failed":
            detail = str(report.longreprtext)[-700:]
        _emit({
            "type": "test", "name": report.nodeid.split("::")[-1], "outcome": report.outcome,
            "duration": round(report.duration, 3), "detail": detail,
        })
