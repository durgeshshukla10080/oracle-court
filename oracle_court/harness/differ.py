"""Differential finder: search for the smallest input on which `solution` disagrees with the oracle.

Used by the repair loop (to turn a surviving breaker into a new test, or to explain a failing alternate).
"""
import json
import os
import random
import sys

sys.path.insert(0, os.getcwd())  # python -I does not add the script directory

from hypothesis import HealthCheck, find, settings
from hypothesis.errors import NoSuchExample

import ochelpers as H
import oracle as _oracle_mod
import strategies as S

META = json.load(open("meta.json"))
FUNC = META["func"]
BUDGET = int(os.environ.get("OC_DIFF_BUDGET", "4000"))
SEED = int(os.environ.get("OC_SEED", "1"))
ONLY = [int(x) for x in os.environ.get("OC_DIFF_RULES", "").split(",") if x]


def emit(data):
    with open("oc_differ.json", "w") as fh:
        json.dump(data, fh)


try:
    import solution as _sol

    fn = getattr(_sol, FUNC)
except BaseException as exc:  # noqa: BLE001
    emit({"found": False, "error": f"{type(exc).__name__}: {exc}"})
    raise SystemExit(0)

oracle = getattr(_oracle_mod, FUNC)
pool = [(r, S.RULES.get(r, S.ANY)) for r in META["rules"] if not ONLY or r in ONLY]
pool.append((0, S.ANY))

for label, strat in pool:
    try:
        args = find(
            strat, lambda a: not H.same(H.outcome(fn, a), H.outcome(oracle, a)),
            settings=settings(max_examples=BUDGET, database=None, deadline=None,
                              suppress_health_check=list(HealthCheck)),
            random=random.Random(SEED),
        )
    except NoSuchExample:
        continue
    want, got = H.outcome(oracle, args), H.outcome(fn, args)
    emit({"found": True, "rule": label, "args": repr(tuple(args)), "want": [want[0], repr(want[1])],
          "got": [got[0], repr(got[1])]})
    raise SystemExit(0)

emit({"found": False})
