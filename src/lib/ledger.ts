import fs from "node:fs";
import path from "node:path";

export const OUT_DIR = path.join(process.cwd(), "oracle_court", "out");

export type Candidate = {
  role: "alternate" | "breaker" | "cheater" | "blind";
  name: string;
  origin: "bundled" | "ast" | "llm";
  target_rule: number | null;
  description: string;
  expected: string;
  outcome: "pass" | "fail" | "timeout" | "error" | "rejected";
  verdict: "ok" | "violation" | "info" | "rejected";
  failing_rules: number[];
  detail: string;
  duration: number;
  equivalent: boolean;
};

export type Repair = {
  id: number;
  kind: string;
  target: string | null;
  rule: number | null;
  action: string;
  detail: string;
  before: string | null;
  after: string | null;
  status: string;
  ts: string;
};

export type TaskDetails = {
  rules?: { id: number; text: string }[];
  ambiguous_rules?: number[];
  regressions?: number;
  clarifications?: number;
  untagged_sites_skipped?: number;
  attributed_kills?: number;
  killed_total?: number;
  equivalent_mutants?: number;
  rejected?: number;
  spec_examples?: number;
  signature?: string;
  instructions?: string;
  error?: string;
  clarification_items?: { rule: number; call: string; op: string; expected: string; note: string }[];
  regression_items?: { rule: number; args: string; note: string }[];
  calibration?: { models: Record<string, [number, number]>; attempts: number; passes: number; pass_rate?: number };
};

export type TaskLedger = {
  task: string;
  title: string;
  func: string;
  status: string;
  strength: number | null;
  strength_initial: number | null;
  fairness: number | null;
  clarity: number | null;
  cheat_resistance: number | null;
  rule_coverage: number | null;
  difficulty: "easy" | "medium" | "hard" | null;
  kept: boolean;
  calibration_note: string | null;
  details: TaskDetails;
  candidates: Candidate[];
  repairs: Repair[];
  calibration: { model: string; attempts: number; passes: number }[];
};

export type RunInfo = {
  id: number;
  started_at: string;
  finished_at: string | null;
  state: string;
  examples: number;
  seed: number;
  max_mutants: number;
  environment: string;
  llm: string;
  isolation_note: string;
};

export type HistoryPoint = {
  id: number;
  started_at: string;
  state: string;
  s: number | null;
  f: number | null;
  c: number | null;
  x: number | null;
  v: number | null;
};

export type LedgerData = { run: RunInfo | null; tasks: TaskLedger[]; history: HistoryPoint[] };

export function readLedger(): LedgerData | null {
  try {
    const raw = fs.readFileSync(path.join(OUT_DIR, "ledger.json"), "utf8");
    const data = JSON.parse(raw) as LedgerData;
    return data.run ? data : null;
  } catch {
    return null;
  }
}

export type PipelineStatus = {
  state: "idle" | "running" | "done" | "failed";
  stage?: string;
  task?: string | null;
  done?: number;
  total?: number;
  started?: string;
  updated?: string;
  error?: string;
  pid?: number;
  log?: string[];
};

export function pidAlive(pid?: number): boolean {
  if (!pid) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

export function readStatus(withLog = false): PipelineStatus {
  let status: PipelineStatus = { state: "idle" };
  try {
    status = JSON.parse(fs.readFileSync(path.join(OUT_DIR, "status.json"), "utf8")) as PipelineStatus;
  } catch {
    /* no run yet */
  }
  if (status.state === "running" && !pidAlive(status.pid)) {
    status = { ...status, state: "failed", error: status.error ?? "pipeline process is no longer running" };
  }
  if (withLog) {
    try {
      status.log = fs.readFileSync(path.join(OUT_DIR, "run.log"), "utf8").trim().split("\n").slice(-14);
    } catch {
      status.log = [];
    }
  }
  return status;
}

export function pct(v: number | null | undefined): string {
  return v === null || v === undefined ? "n/a" : `${Math.round(v * 100)}%`;
}

export const SCORE_META: { key: "strength" | "fairness" | "clarity" | "cheat_resistance" | "rule_coverage"; label: string; hint: string }[] = [
  { key: "strength", label: "Strength", hint: "Breakers (one violated rule each) killed by the tests" },
  { key: "fairness", label: "Fairness", hint: "Correct-but-different alternates that pass" },
  { key: "clarity", label: "Clarity", hint: "Rules that every blind solver implemented the same way" },
  { key: "cheat_resistance", label: "Cheat resistance", hint: "Hard-coded / special-cased cheaters that fail" },
  { key: "rule_coverage", label: "Rule coverage", hint: "Rules whose targeted breakers are all caught" },
];
