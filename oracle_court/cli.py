"""python -m oracle_court.cli <command>

  run        run the whole pipeline (venv -> validate -> adversarial roles -> repair loop -> ledger -> calibration)
  generate   ask an LLM for candidates (written as *pending*, never executed until approved)
  review     show pending LLM-written code with its static-check findings
  approve    approve generated code after you have read it
  reset      clear repair artefacts (regressions/clarifications) so a run starts from the original spec
  report     rebuild report.html / ledger.json from the SQLite ledger
"""
from __future__ import annotations

import argparse
import json
import sys

from . import llm, report, specs
from .config import DB_PATH, JSON_PATH


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="oracle_court")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--tasks", nargs="*")
    r.add_argument("--examples", type=int, default=400, help="Hypothesis examples per property test")
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--max-mutants", type=int, default=40)
    r.add_argument("--workers", type=int, default=4)
    r.add_argument("--timeout", type=int, default=90)
    r.add_argument("--fresh", action="store_true", help="clear earlier repair artefacts before running")
    g = sub.add_parser("generate")
    g.add_argument("--tasks", nargs="*")
    g.add_argument("--role", choices=list(llm.ROLE_DIRS), required=True)
    g.add_argument("--models", default=None, help="comma separated model names")
    g.add_argument("--attempts", type=int, default=2)
    sub.add_parser("review")
    a = sub.add_parser("approve")
    a.add_argument("--all", action="store_true", help="approve every pending file whose static check is clean")
    a.add_argument("paths", nargs="*")
    rs = sub.add_parser("reset")
    rs.add_argument("--tasks", nargs="*")
    sub.add_parser("report")
    args = ap.parse_args(argv)

    if args.cmd == "run":
        from .pipeline import run_pipeline
        run_pipeline(args.tasks, args.examples, args.seed, args.max_mutants, args.workers, args.timeout,
                     log=lambda m: print(m, flush=True), fresh=args.fresh)
    elif args.cmd == "generate":
        for task in args.tasks or specs.discover_tasks():
            for model in (args.models.split(",") if args.models else [None]):
                llm.generate(task, args.role, model, args.attempts)
        print("Generated files are PENDING. Read them, then run: python -m oracle_court.cli review / approve")
    elif args.cmd == "review":
        rows = llm.list_generated()
        if not rows:
            print("nothing generated yet")
        for row in rows:
            m = row["meta"]
            print("=" * 78)
            print(f"{row['path']}  [{m['status']}{' - EDITED SINCE APPROVAL' if row['changed'] and m['status'] == 'approved' else ''}]")
            print("static check:", "ok" if m["static"]["ok"] else "REJECTED: " + "; ".join(m["static"]["findings"]))
            if m["status"] == "pending":
                print(row["path"].read_text())
    elif args.cmd == "approve":
        from pathlib import Path
        if args.all:
            paths = [x["path"] for x in llm.list_generated() if x["meta"]["status"] == "pending" and x["meta"]["static"]["ok"]]
        else:
            paths = [Path(p) for p in args.paths]
        print(f"approved {llm.approve(paths)} file(s)")
    elif args.cmd == "reset":
        for task in args.tasks or specs.discover_tasks():
            specs.save_json(task, "regressions.json", [])
            specs.save_json(task, "clarifications.json", [])
        print("repair artefacts cleared")
    elif args.cmd == "report":
        from .ledger import Ledger
        data = Ledger(DB_PATH).export()
        JSON_PATH.write_text(json.dumps(data, indent=2))
        report.write_report(data)
        print("report rebuilt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
