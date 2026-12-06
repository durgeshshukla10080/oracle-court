"""Generic property-based test module. Generated tests are tagged with rule numbers in their names:

    test_R<k>_example_<i>      executable spec example (checked against the literal expected value)
    test_R<k>_regression_<i>   input added by the repair loop (checked against the oracle)
    test_R<k>_property         Hypothesis: solution == oracle on rule-focused inputs
    test_general_property      Hypothesis: solution == oracle on broad inputs
"""
import ast
import json
import os

from hypothesis import HealthCheck, given, seed, settings

import ochelpers as H
import oracle as _oracle_mod
import strategies as S

META = json.load(open("meta.json"))
FUNC = META["func"]
N_EXAMPLES = int(os.environ.get("OC_EXAMPLES", "400"))
SEED = int(os.environ.get("OC_SEED", "1"))

try:
    import solution as _solution_mod

    _fn = getattr(_solution_mod, FUNC)
    _load_error = None
except BaseException as exc:  # noqa: BLE001
    _fn = None
    _load_error = f"{type(exc).__name__}: {exc}"

_oracle = getattr(_oracle_mod, FUNC)


def _get_fn():
    if _load_error:
        raise AssertionError(f"solution failed to load: {_load_error}")
    return _fn


def _check(args):
    if not isinstance(args, tuple):
        raise TypeError(f"strategies must yield argument tuples, got {type(args).__name__}")
    fn = _get_fn()
    H.assert_same(H.outcome(fn, args), H.outcome(_oracle, args), args)


def test_load():
    _get_fn()


def _example_test(ex):
    def run():
        args = ast.literal_eval(ex["args"])
        want = ("err", ex["expected"]) if ex["op"] == "raises" else ("ok", ast.literal_eval(ex["expected"]))
        H.assert_same(H.outcome(_get_fn(), args), want, args)
    return run


def _regression_test(item):
    def run():
        _check(ast.literal_eval(item["args"]))
    return run


def _property(strategy):
    @seed(SEED)
    @settings(max_examples=N_EXAMPLES, deadline=None, database=None, print_blob=False,
              suppress_health_check=list(HealthCheck))
    @given(args=strategy)
    def run(args):
        _check(args)
    return run


def _register(name, fn):
    fn.__name__ = name
    fn.__qualname__ = name
    globals()[name] = fn


for _i, _ex in enumerate(META["examples"]):
    _register(f"test_R{_ex['rule']}_example_{_i}", _example_test(_ex))
for _i, _rg in enumerate(META["regressions"]):
    _register(f"test_R{_rg['rule']}_regression_{_i}", _regression_test(_rg))
for _rule in META["rules"]:
    _register(f"test_R{_rule}_property", _property(S.RULES.get(_rule, S.ANY)))
_register("test_general_property", _property(S.ANY))
