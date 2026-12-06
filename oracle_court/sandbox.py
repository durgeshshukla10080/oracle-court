"""Process-level sandbox (no Docker).

* fresh virtualenv per pipeline run (wheels come from pip's cache)
* fresh temp directory per candidate
* subprocess with a stripped environment (no API keys), timeout, process-group kill and rlimits
* network blocked by the harness' pytest plugin, imports restricted by a guard + static check
"""
from __future__ import annotations

import json
import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .config import ALLOWED_IMPORTS, REQUIREMENTS


def _build_env() -> dict:
    """Environment for venv/pip setup only. Still no secrets."""
    keep = ("PATH", "HOME", "LANG", "LC_ALL", "PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL", "PIP_CACHE_DIR",
            "HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE")
    env = {k: v for k, v in os.environ.items() if k in keep}
    env.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    return env


def build_venv(dest: Path, log=print) -> tuple[str, str]:
    """Create a clean venv with pytest + hypothesis. Returns (python_path, description)."""
    env = _build_env()
    errors = []
    for label, cmd in (
        ("venv", [sys.executable, "-m", "venv", str(dest)]),
        ("virtualenv", [sys.executable, "-m", "virtualenv", "-q", str(dest)]),
    ):
        shutil.rmtree(dest, ignore_errors=True)
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
        py = dest / "bin" / "python"
        if proc.returncode == 0 and py.exists() and (dest / "bin" / "pip").exists():
            log(f"  created clean environment with {label}")
            inst = subprocess.run(
                [str(py), "-m", "pip", "install", "-q", *REQUIREMENTS],
                capture_output=True, text=True, env=env, timeout=420,
            )
            if inst.returncode == 0:
                return str(py), f"fresh {label} at temp dir"
            errors.append(f"pip install failed: {inst.stderr[-300:]}")
        else:
            errors.append(f"{label}: {(proc.stderr or proc.stdout)[-200:].strip()}")
    # last resort: host interpreter if it already has the test stack
    probe = subprocess.run([sys.executable, "-c", "import pytest, hypothesis"], capture_output=True, env=env)
    if probe.returncode == 0:
        log("  WARNING: could not create a venv, using host interpreter (reduced isolation)")
        return sys.executable, "host interpreter (venv unavailable - reduced isolation)"
    raise RuntimeError("Could not create a virtualenv: " + " | ".join(errors) +
                       " (try `apt install python3-venv` or `pip install virtualenv`)")


def stripped_env(workdir: str, extra: dict | None = None) -> dict:
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": workdir,
        "TMPDIR": workdir,
        "LANG": "C.UTF-8",
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
        "OC_ALLOWED_IMPORTS": ",".join(sorted(ALLOWED_IMPORTS)),
    }
    env.update(extra or {})
    return env


def _limits(cpu_seconds: int):
    def apply():
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 5))
        resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
        resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
        resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
        os.setsid()
    return apply


def run_sandboxed(python: str, files: dict[str, str], argv: list[str], timeout: int,
                  env_extra: dict | None = None, collect: tuple[str, ...] = ()) -> dict:
    """Run `python -I -B <argv>` inside a throwaway directory. Returns output + collected files."""
    work = tempfile.mkdtemp(prefix="oc_run_")
    try:
        for name, content in files.items():
            Path(work, name).write_text(content)
        t0 = time.time()
        proc = subprocess.Popen(
            [python, "-I", "-B", *argv], cwd=work, env=stripped_env(work, env_extra),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            preexec_fn=_limits(timeout + 5),
        )
        timed_out = False
        try:
            out, _ = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            out, _ = proc.communicate()
        collected = {}
        for name in collect:
            p = Path(work, name)
            if p.exists():
                collected[name] = p.read_text(errors="replace")
        return {
            "returncode": proc.returncode, "timed_out": timed_out,
            "output": out.decode("utf-8", "replace")[-2500:], "files": collected,
            "duration": round(time.time() - t0, 2),
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def parse_results(raw: str) -> tuple[int | None, list[dict]]:
    expected, tests = None, []
    for line in raw.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("type") == "collected":
            expected = row["n"]
        elif row.get("type") == "test":
            tests.append(row)
    return expected, tests
