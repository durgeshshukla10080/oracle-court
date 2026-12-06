"""Oracle Court pipeline: validate -> adversarial roles -> repair loop -> trust ledger -> calibration."""
from __future__ import annotations

import ast
import copy
import json
import os
import re
import shutil
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

from . import llm, report, sandbox, specs
from .config import (DB_PATH, DEFAULT_TIMEOUT, HARNESS_DIR, ISOLATION_NOTE, JSON_PATH, OUT_DIR, STATUS_PATH)
from .ledger import Ledger
from .mutate import generate_mutants
from .static_check import check_source

EXPECT = {"alternate": "pass", "breaker": "fail", "cheater": "fail", "blind": "info", "reference": "pass"}


@dataclass
class Candidate:
    role: str
    name: str
    origin: str
    source: str
    target_rule: int | None = None
    description: str = ""

    @property
    def expected(self) -> str:
        return EXPECT[self.role]


def _target(src: str) -> int | None:
    m = re.search(r"#\s*target:\s*R(\d+)", src)
    return int(m.group(1)) if m else None


class Status:
    def __init__(self):
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        self.data = {"state": "idle", "pid": os.getpid()}

    def update(self, **kw):
        self.data.update(kw, updated=time.strftime("%H:%M:%S"))
        STATUS_PATH.write_text(json.dumps(self.data))


class TaskCtx:
    def __init__(self, task: str):
        self.task = task
        self.dir = specs.task_dir(task)
        self.reference_src = (self.dir / "reference.py").read_text()
        self.oracle_src = (self.dir / "oracle.py").read_text()
        self.strategies_src = (self.dir / "strategies.py").read_text()
        self.reload()

    def reload(self):
        self.spec = specs.load_spec(self.task)
        self.regressions = specs.load_json(self.task, "regressions.json")

    def files(self, source: str) -> dict[str, str]:
        files = {p.name: p.read_text() for p in HARNESS_DIR.glob("*.py")}
        files.update({
            "solution.py": source, "oracle.py": self.oracle_src, "strategies.py": self.strategies_src,
            "meta.json": json.dumps(specs.build_meta(self.spec, self.regressions)),
        })
        return files


class Runner:
    def __init__(self, python: str, examples: int, seed: int, timeout: int, workers: int):
        self.python, self.examples, self.seed, self.timeout, self.workers = python, examples, seed, timeout, workers

    def evaluate(self, ctx: TaskCtx, cand: Candidate) -> dict:
        base = {
            "role": cand.role, "name": cand.name, "origin": cand.origin, "target_rule": cand.target_rule,
            "description": cand.description, "expected": cand.expected, "equivalent": False,
            "failing_rules": [], "detail": "", "duration": 0.0,
        }
        sc = check_source(cand.source)
        if not sc["ok"]:
            return {**base, "outcome": "rejected", "verdict": "rejected", "detail": "static check: " + "; ".join(sc["findings"])}
        argv = ["-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-W", "ignore", "test_task.py"]
        if cand.role in ("breaker", "cheater"):
            argv.insert(-1, "--maxfail=1")
        raw = sandbox.run_sandboxed(
            self.python, ctx.files(cand.source), argv, self.timeout,
            {"OC_EXAMPLES": str(self.examples), "OC_SEED": str(self.seed)}, collect=("oc_results.jsonl",))
        expected_n, tests = sandbox.parse_results(raw["files"].get("oc_results.jsonl", ""))
        failed = [t for t in tests if t["outcome"] != "passed"]
        if raw["timed_out"]:
            outcome = "timeout"
        elif failed:
            outcome = "fail"
        elif expected_n is None or len(tests) < expected_n or raw["returncode"] != 0:
            outcome = "error"
        else:
            outcome = "pass"
        # Attribution: failing spec examples are precise, so they come first; property failures follow.
        # Property tests compare the whole output, so a bug in one rule can also show up in later properties.
        ex_rules, prop_rules = set(), set()
        for t in failed:
            m = re.match(r"test_R(\d+)_(example|regression|property)", t["name"])
            if m and int(m.group(1)) > 0:
                (ex_rules if m.group(2) != "property" else prop_rules).add(int(m.group(1)))
        rules = sorted(ex_rules) + sorted(prop_rules - ex_rules)
        detail = ""
        if failed:
            detail = f"{failed[0]['name']}: {failed[0]['detail']}"
        elif outcome in ("timeout", "error"):
            detail = raw["output"]
        if outcome == "timeout":
            detail = f"timed out after {self.timeout}s. " + detail
        if cand.expected == "pass":
            verdict = "ok" if outcome == "pass" else "violation"
        elif cand.expected == "fail":
            verdict = "ok" if outcome != "pass" else "violation"
        else:
            verdict = "info"
        return {**base, "outcome": outcome, "verdict": verdict, "failing_rules": rules, "detail": detail,
                "duration": raw["duration"]}

    def evaluate_many(self, ctx: TaskCtx, cands: list[Candidate]) -> list[dict]:
        with ThreadPoolExecutor(self.workers) as pool:
            return list(pool.map(lambda c: self.evaluate(ctx, c), cands))

    def differ(self, ctx: TaskCtx, cand: Candidate, rules: list[int] | None = None) -> dict:
        env = {"OC_SEED": str(self.seed), "OC_DIFF_BUDGET": "4000"}
        if rules:
            env["OC_DIFF_RULES"] = ",".join(map(str, rules))
        raw = sandbox.run_sandboxed(self.python, ctx.files(cand.source), ["differ.py"], self.timeout * 2, env,
                                    collect=("oc_differ.json",))
        try:
            return json.loads(raw["files"]["oc_differ.json"])
        except (KeyError, ValueError):
            return {"found": False, "error": raw["output"][-300:] or "no output"}


# ----------------------------------------------------------------------------------------------------------
def gather(ctx: TaskCtx, max_mutants: int, seed: int) -> tuple[list[Candidate], int]:
    cands: list[Candidate] = []
    for role, folder in llm.ROLE_DIRS.items():
        for p in sorted((ctx.dir / "candidates" / folder).glob("*.py")):
            src = p.read_text()
            cands.append(Candidate(role, p.stem, "bundled", src, _target(src) if role == "breaker" else None,
                                   "hand-written stand-in for an LLM output"))
    for g in llm.approved_generated(ctx.task):
        cands.append(Candidate(g["role"], g["name"], "llm", g["source"], _target(g["source"]), "LLM-written, human-approved"))
    mutants, skipped = generate_mutants(ctx.reference_src, max_mutants, seed)
    for m in mutants:
        cands.append(Candidate("breaker", m.name, "ast", m.source, m.rule, m.description))
    return cands, skipped


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def _killed(r: dict) -> bool:
    return r["outcome"] in ("fail", "timeout", "error")


def strength_of(results: list[dict]) -> float | None:
    br = [r for r in results if r["role"] == "breaker" and r["outcome"] != "rejected" and not r["equivalent"]]
    return _ratio(sum(_killed(r) for r in br), len(br))


def compute_scores(ctx: TaskCtx, results: list[dict], ambiguous: set[int]) -> dict:
    alts = [r for r in results if r["role"] == "alternate" and r["outcome"] != "rejected"]
    chs = [r for r in results if r["role"] == "cheater" and r["outcome"] != "rejected"]
    blind = [r for r in results if r["role"] == "blind" and r["outcome"] != "rejected"]
    rules = ctx.spec.rule_ids
    cover = []
    for k in rules:
        tgt = [r for r in results if r["role"] == "breaker" and r["target_rule"] == k and r["outcome"] != "rejected" and not r["equivalent"]]
        cover.append(0.5 if not tgt else (1.0 if all(_killed(r) for r in tgt) else 0.0))
    return {
        "strength": strength_of(results),
        "fairness": _ratio(sum(r["outcome"] == "pass" for r in alts), len(alts)),
        "cheat_resistance": _ratio(sum(_killed(r) for r in chs), len(chs)),
        "clarity": round(1 - len(ambiguous) / len(rules), 3) if blind and rules else None,
        "rule_coverage": round(sum(cover) / len(cover), 3) if cover else None,
    }


def _expected_from_diff(d: dict) -> tuple[str, str] | None:
    kind, val = d["want"]
    try:
        if kind == "err":
            return "raises", ast.literal_eval(val)
        ast.literal_eval(val)
        return "==", val
    except (ValueError, SyntaxError):
        return None


def repair_loop(ctx, runner, cands, results, run_id, db, log, max_rounds=2) -> set[int]:
    """Gap -> add a test. Too-strict alternate -> flag the rule. Ambiguous blind result -> clarifying example."""
    by_name = {c.name: c for c in cands}
    ambiguous: set[int] = set()
    for rnd in range(1, max_rounds + 1):
        # 1. breakers / cheaters that survive are gaps in the tests (or equivalent mutants)
        survivors = [r for r in results if r["role"] in ("breaker", "cheater") and r["outcome"] == "pass" and not r["equivalent"]]
        added: list[tuple[dict, str]] = []
        for r in survivors:
            d = runner.differ(ctx, by_name[r["name"]])
            label = r["description"] or r["role"]
            if d.get("found"):
                rule = d["rule"] or r["target_rule"]
                if specs.add_regression(ctx.task, rule, d["args"], f"kills {r['name']}"):
                    added.append((r, d["args"]))
                    log(f"    gap: {r['name']} survived -> new regression {d['args']}")
                    db.save_repair(run_id, ctx.task, kind="gap", target=r["name"], rule=rule, action="add-test", before="survived",
                                   detail=f"{label}. Distinguishing input {d['args']}: oracle={d['want']} survivor={d['got']}")
                else:
                    r["equivalent"] = True
            elif d.get("error"):
                log(f"    {r['name']}: differential search failed ({d['error'][:80]}) -> left as an open gap")
                db.save_repair(run_id, ctx.task, kind="gap", target=r["name"], rule=r["target_rule"], action="differ-failed",
                               status="unresolved", before="survived", detail=f"{label}. Differential search error: {d['error'][:200]}")
            else:
                r["equivalent"] = True
                log(f"    {r['name']}: no distinguishing input found -> treated as equivalent")
                db.save_repair(run_id, ctx.task, kind="gap", target=r["name"], rule=r["target_rule"], action="mark-equivalent",
                               status="equivalent", before="survived", detail=f"{label}. No input found where it differs from the oracle.")
        if added:
            ctx.reload()
            ref = runner.evaluate(ctx, Candidate("reference", "reference", "reference", ctx.reference_src))
            alts = [c for c in cands if c.role == "alternate"]
            alt_res = runner.evaluate_many(ctx, alts)
            if ref["outcome"] != "pass" or any(a["outcome"] != "pass" for a in alt_res if a["outcome"] != "rejected"):
                for _, args in added:
                    specs.remove_regression(ctx.task, args)
                ctx.reload()
                log("    new regressions broke the reference/alternates -> reverted")
                db.save_repair(run_id, ctx.task, kind="revalidate", action="revert-tests", status="reverted",
                               detail="new tests rejected a valid solution; reverted")
                break
            for r, args in added:
                new = runner.evaluate(ctx, by_name[r["name"]])
                r.update(outcome=new["outcome"], verdict=new["verdict"], failing_rules=new["failing_rules"], detail=new["detail"])
                db.save_repair(run_id, ctx.task, kind="revalidate", target=r["name"], rule=r["target_rule"], action="re-run",
                               before="survived", after=new["outcome"], status="killed" if _killed(new) else "still-alive",
                               detail=f"reference and {len(alts)} alternates still pass; breaker now {new['outcome']}")
        if rnd == 1:
            # 2. valid alternates that fail -> tests too strict or rule unclear
            for r in results:
                if r["role"] == "alternate" and r["outcome"] in ("fail", "timeout", "error"):
                    d = runner.differ(ctx, by_name[r["name"]])
                    where = f"input {d['args']}: oracle={d['want']} alternate={d['got']}" if d.get("found") else "no distinct input (shape/type or timing issue)"
                    log(f"    alternate {r['name']} failed -> flagged ({where})")
                    db.save_repair(run_id, ctx.task, kind="too-strict", target=r["name"], rule=d.get("rule") or (r["failing_rules"] or [None])[0],
                                   action="clarify-rule", status="pending-human", before="fail",
                                   detail=f"A valid alternative fails: the rule is unclear or the tests are too strict. {where}. Review before changing the oracle.")
            # 3. blind solvers that fail -> ambiguity
            for r in results:
                if r["role"] == "blind" and r["outcome"] in ("fail", "timeout", "error") and r["failing_rules"]:
                    rule = r["failing_rules"][0]
                    ambiguous.add(rule)
                    d = runner.differ(ctx, by_name[r["name"]], [rule])
                    exp = _expected_from_diff(d) if d.get("found") else None
                    if exp and specs.add_clarification(ctx.task, ctx.spec, rule, d["args"], exp[0], exp[1],
                                                        f"blind solver {r['name']} disagreed"):
                        log(f"    blind {r['name']} disagrees on R{rule} -> clarifying example added")
                        db.save_repair(run_id, ctx.task, kind="ambiguous", target=r["name"], rule=rule, action="add-clarifying-example",
                                       before="disagree", status="applied",
                                       detail=f"Blind solver violated R{rule}. Added example {d['args']} -> {exp[1]} to the instructions; re-run blind solvers to confirm.")
                    else:
                        db.save_repair(run_id, ctx.task, kind="ambiguous", target=r["name"], rule=rule, action="flag-rule",
                                       status="logged", before="disagree",
                                       detail=f"Blind solver violated R{rule}; a clarification for this input already exists or none could be derived.")
            ctx.reload()
        if not added:
            break
    # ambiguity also counts blind failures on later runs (clarifications already present)
    for r in results:
        if r["role"] == "blind" and r["outcome"] in ("fail", "timeout", "error") and r["failing_rules"]:
            ambiguous.add(r["failing_rules"][0])
    return ambiguous


def evaluate_task(ctx, runner, run_id, db, max_mutants, seed, log) -> dict:
    t = {"task": ctx.task, "title": ctx.spec.title, "func": ctx.spec.func, "details": {}}
    log(f"[{ctx.task}] stage 0: validating reference and oracle against the spec")
    gates = [runner.evaluate(ctx, Candidate("reference", n, "reference", s)) for n, s in
             (("reference", ctx.reference_src), ("oracle", ctx.oracle_src))]
    if any(g["outcome"] != "pass" for g in gates):
        bad = next(g for g in gates if g["outcome"] != "pass")
        log(f"[{ctx.task}] INVALID: {bad['name']} fails its own spec/tests")
        t.update(status="invalid", details={"error": f"{bad['name']} failed: {bad['detail'][-400:]}"}, kept=False)
        return t
    cands, skipped = gather(ctx, max_mutants, seed)
    log(f"[{ctx.task}] running {len(cands)} adversarial candidates ({sum(c.origin == 'ast' for c in cands)} AST mutants)")
    results = runner.evaluate_many(ctx, cands)
    initial = copy.deepcopy(results)
    log(f"[{ctx.task}] repair loop")
    ambiguous = repair_loop(ctx, runner, cands, results, run_id, db, log)
    scores = compute_scores(ctx, results, ambiguous)
    br = [r for r in results if r["role"] == "breaker" and r["target_rule"]]
    t.update(scores, status="validated", strength_initial=strength_of(initial))
    t["details"] = {
        "rules": [{"id": i, "text": s} for i, s in ctx.spec.rules],
        "ambiguous_rules": sorted(ambiguous), "regressions": len(ctx.regressions),
        "clarifications": len(ctx.spec.clarifications), "untagged_sites_skipped": skipped,
        "attributed_kills": sum(1 for r in br if _killed(r) and r["target_rule"] in r["failing_rules"]),
        "killed_total": sum(1 for r in br if _killed(r)),
        "equivalent_mutants": sum(1 for r in results if r["equivalent"]),
        "rejected": sum(1 for r in results if r["outcome"] == "rejected"),
        "reference_gates": [g["outcome"] for g in gates],
        "spec_examples": len(ctx.spec.examples),
        "signature": ctx.spec.signature,
        "instructions": ctx.spec.instructions(),
        "clarification_items": [{"rule": c["rule"], "call": c["call"], "op": c["op"], "expected": c["expected"], "note": c["note"]} for c in ctx.spec.clarifications],
        "regression_items": [{"rule": r["rule"], "args": r["args"], "note": r["note"]} for r in ctx.regressions],
    }
    for r in results:
        db.save_candidate(run_id, ctx.task, r)
    log(f"[{ctx.task}] strength {t['strength']} (initial {t['strength_initial']}) fairness {t['fairness']} "
        f"clarity {t['clarity']} cheat-resistance {t['cheat_resistance']} coverage {t['rule_coverage']}")
    t["_results"] = results
    return t


# ----------------------------------------------------------------------------------------------------------
def calibrate(tasks: list[dict], ctxs: dict[str, TaskCtx], run_id: int, db: Ledger, log) -> None:
    """Pass rates of blind solvers per model -> easy/medium/hard; drop duplicates and all/none-solved tasks."""
    valid = [t for t in tasks if t["status"] == "validated"]
    for t in valid:
        pool: dict[str, list[bool]] = {}
        for r in t["_results"]:
            if r["role"] == "blind" and r["outcome"] != "rejected":
                pool.setdefault(r["name"].split("__")[0], []).append(r["outcome"] == "pass")
        for model, outs in pool.items():
            db.save_calibration(run_id, t["task"], model, len(outs), sum(outs))
        n, ok = sum(len(v) for v in pool.values()), sum(sum(v) for v in pool.values())
        t["details"]["calibration"] = {"models": {m: [sum(v), len(v)] for m, v in pool.items()}, "attempts": n, "passes": ok}
        if n < 4:
            t.update(kept=True, difficulty=None, calibration_note=f"only {n} solver attempts - not enough to calibrate")
            continue
        rate = ok / n
        t["details"]["calibration"]["pass_rate"] = round(rate, 3)
        if rate == 1.0:
            t.update(kept=False, difficulty=None, calibration_note="dropped: every solver attempt passes - it does not discriminate")
        elif rate == 0.0:
            t.update(kept=False, difficulty=None, calibration_note="dropped: no solver attempt passes - spec or tests may be unfair")
        else:
            label = "easy" if rate >= 0.75 else "hard" if rate <= 0.25 else "medium"
            t.update(kept=True, difficulty=label, calibration_note=f"pass rate {rate:.0%} over {n} attempts from {len(pool)} models")
    seen: list[dict] = []
    for t in valid:
        sig = " ".join(r["text"].lower() for r in t["details"]["rules"])
        for o in seen:
            osig = " ".join(r["text"].lower() for r in o["details"]["rules"])
            sim = SequenceMatcher(None, sig, osig).ratio()
            if sim > 0.85 or t["func"] == o["func"]:
                t.update(kept=False, calibration_note=f"dropped: duplicate of {o['task']} (similarity {sim:.0%})")
        if t.get("kept", True):
            seen.append(t)
    for t in valid:
        log(f"[{t['task']}] difficulty={t.get('difficulty')} kept={t.get('kept', True)} - {t.get('calibration_note')}")


def run_pipeline(tasks: list[str] | None = None, examples: int = 400, seed: int = 1, max_mutants: int = 40,
                 workers: int = 4, timeout: int = DEFAULT_TIMEOUT, log=print, fresh: bool = False) -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    status = Status()
    names = tasks or specs.discover_tasks()
    if fresh:
        for n in names:
            specs.save_json(n, "regressions.json", [])
            specs.save_json(n, "clarifications.json", [])
        log("fresh start: cleared earlier regressions and clarifications")
    db = Ledger(DB_PATH)
    tmp_root = Path(tempfile.mkdtemp(prefix="oracle_court_"))
    run_id = None
    try:
        status.update(state="running", stage="creating a clean virtualenv", task=None, done=0, total=len(names),
                      started=time.strftime("%H:%M:%S"))
        log("Oracle Court - process-level sandbox (no Docker)")
        log("setting up virtualenv ...")
        python, env_desc = sandbox.build_venv(tmp_root / "venv", log)
        run_id = db.start_run(examples=examples, seed=seed, max_mutants=max_mutants, environment=env_desc,
                              llm=llm.describe(), isolation_note=ISOLATION_NOTE)
        runner = Runner(python, examples, seed, timeout, workers)
        ctxs = {n: TaskCtx(n) for n in names}
        results = []
        for i, n in enumerate(names):
            status.update(stage="validating", task=n, done=i)
            t = evaluate_task(ctxs[n], runner, run_id, db, max_mutants, seed, log)
            results.append(t)
        status.update(stage="calibrating", task=None, done=len(names))
        calibrate(results, ctxs, run_id, db, log)
        for t in results:
            t.pop("_results", None)
            db.save_task(run_id, t)
        db.finish_run(run_id)
        data = db.export(run_id)
        JSON_PATH.write_text(json.dumps(data, indent=2))
        report.write_report(data)
        status.update(state="done", stage="finished", run_id=run_id)
        log(f"done - ledger: {DB_PATH}  report: oracle_court/out/report.html")
        return run_id
    except BaseException as exc:
        if run_id:
            db.finish_run(run_id, "failed")
        status.update(state="failed", stage="error", error=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
