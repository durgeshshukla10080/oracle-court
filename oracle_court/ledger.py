"""Trust ledger in SQLite: per task strength, fairness, clarity, cheat resistance and rule coverage."""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
  id INTEGER PRIMARY KEY AUTOINCREMENT, started_at TEXT, finished_at TEXT, state TEXT,
  examples INTEGER, seed INTEGER, max_mutants INTEGER, environment TEXT, llm TEXT, isolation_note TEXT);
CREATE TABLE IF NOT EXISTS task_ledger(
  run_id INTEGER, task TEXT, title TEXT, func TEXT, status TEXT,
  strength REAL, strength_initial REAL, fairness REAL, clarity REAL, cheat_resistance REAL, rule_coverage REAL,
  difficulty TEXT, kept INTEGER, calibration_note TEXT, details TEXT,
  PRIMARY KEY(run_id, task));
CREATE TABLE IF NOT EXISTS candidate_results(
  run_id INTEGER, task TEXT, role TEXT, name TEXT, origin TEXT, target_rule INTEGER, description TEXT,
  expected TEXT, outcome TEXT, verdict TEXT, failing_rules TEXT, detail TEXT, duration REAL,
  equivalent INTEGER DEFAULT 0, phase TEXT);
CREATE TABLE IF NOT EXISTS repairs(
  id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, task TEXT, kind TEXT, target TEXT, rule INTEGER,
  action TEXT, detail TEXT, before TEXT, after TEXT, status TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS calibration(
  run_id INTEGER, task TEXT, model TEXT, attempts INTEGER, passes INTEGER);
"""


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


class Ledger:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def start_run(self, **kw) -> int:
        cur = self.db.execute(
            "INSERT INTO runs(started_at,state,examples,seed,max_mutants,environment,llm,isolation_note) VALUES(?,?,?,?,?,?,?,?)",
            (now(), "running", kw.get("examples"), kw.get("seed"), kw.get("max_mutants"), kw.get("environment"),
             kw.get("llm"), kw.get("isolation_note")))
        self.db.commit()
        return cur.lastrowid

    def finish_run(self, run_id: int, state: str = "done") -> None:
        self.db.execute("UPDATE runs SET finished_at=?, state=? WHERE id=?", (now(), state, run_id))
        self.db.commit()

    def save_task(self, run_id: int, t: dict) -> None:
        self.db.execute(
            "INSERT OR REPLACE INTO task_ledger VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, t["task"], t["title"], t["func"], t["status"], t.get("strength"), t.get("strength_initial"),
             t.get("fairness"), t.get("clarity"), t.get("cheat_resistance"), t.get("rule_coverage"),
             t.get("difficulty"), 1 if t.get("kept", True) else 0, t.get("calibration_note"),
             json.dumps(t.get("details", {}))))
        self.db.commit()

    def save_candidate(self, run_id: int, task: str, r: dict, phase: str = "final") -> None:
        self.db.execute(
            "INSERT INTO candidate_results VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, task, r["role"], r["name"], r["origin"], r.get("target_rule"), r.get("description", ""),
             r["expected"], r["outcome"], r["verdict"], json.dumps(r.get("failing_rules", [])),
             r.get("detail", "")[-900:], r.get("duration", 0), 1 if r.get("equivalent") else 0, phase))
        self.db.commit()

    def save_repair(self, run_id: int, task: str, **kw) -> None:
        self.db.execute(
            "INSERT INTO repairs(run_id,task,kind,target,rule,action,detail,before,after,status,ts) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, task, kw["kind"], kw.get("target"), kw.get("rule"), kw["action"], kw.get("detail", ""),
             kw.get("before"), kw.get("after"), kw.get("status", "applied"), now()))
        self.db.commit()

    def save_calibration(self, run_id: int, task: str, model: str, attempts: int, passes: int) -> None:
        self.db.execute("INSERT INTO calibration VALUES(?,?,?,?,?)", (run_id, task, model, attempts, passes))
        self.db.commit()

    # ---- export -------------------------------------------------------------------------------------------
    def _rows(self, sql: str, *args) -> list[dict]:
        return [dict(r) for r in self.db.execute(sql, args).fetchall()]

    def export(self, run_id: int | None = None) -> dict:
        if run_id is None:
            row = self.db.execute("SELECT id FROM runs ORDER BY id DESC LIMIT 1").fetchone()
            if not row:
                return {"run": None, "tasks": [], "history": []}
            run_id = row["id"]
        run = self._rows("SELECT * FROM runs WHERE id=?", run_id)[0]
        tasks = []
        for t in self._rows("SELECT * FROM task_ledger WHERE run_id=? ORDER BY task", run_id):
            t["details"] = json.loads(t["details"] or "{}")
            t["kept"] = bool(t["kept"])
            cands = self._rows("SELECT * FROM candidate_results WHERE run_id=? AND task=? AND phase='final' ORDER BY role,name", run_id, t["task"])
            for c in cands:
                c["failing_rules"] = json.loads(c["failing_rules"] or "[]")
                c["equivalent"] = bool(c["equivalent"])
            t["candidates"] = cands
            t["repairs"] = self._rows("SELECT * FROM repairs WHERE run_id=? AND task=? ORDER BY id", run_id, t["task"])
            t["calibration"] = self._rows("SELECT model,attempts,passes FROM calibration WHERE run_id=? AND task=?", run_id, t["task"])
            tasks.append(t)
        history = []
        for r in self._rows("SELECT id, started_at, state FROM runs ORDER BY id DESC LIMIT 15"):
            agg = self._rows(
                "SELECT AVG(strength) s, AVG(fairness) f, AVG(clarity) c, AVG(cheat_resistance) x, AVG(rule_coverage) v FROM task_ledger WHERE run_id=?",
                r["id"])[0]
            history.append({**r, **agg})
        return {"run": run, "tasks": tasks, "history": history}
