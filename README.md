# Oracle Court

**A testing framework that tests the tests.**

When you grade code (yours, a student's, or an LLM's) against a test suite, the verdict is only as trustworthy as the suite. Oracle Court puts a test suite *on trial*: it throws adversarial candidate solutions at it and measures whether the suite convicts the guilty, acquits the innocent, and leaves no ambiguity in the spec.

Each task is a natural-language spec with numbered rules (`R1`, `R2`, …), a property-based test harness (pytest + Hypothesis), and an independent oracle. Oracle Court then runs four kinds of "witnesses" against the harness and produces a **trust ledger** with scores for strength, fairness, clarity, cheat-resistance and rule coverage.

---

## How it works

```
spec.md ─► validate reference + oracle ─► adversarial roles ─► repair loop ─► trust ledger ─► calibration
```

| Role | Source | Expected result | What it measures |
|---|---|---|---|
| **Alternate solvers** | Bundled + optional LLM | Pass | **Fairness**: a correct but differently written solution must not be rejected |
| **Breakers** | Bundled + optional LLM + AST mutation engine | Fail | **Strength / rule coverage**: each breaker violates exactly one rule; a survivor is a test gap |
| **Cheaters** | Bundled + optional LLM | Fail | **Cheat resistance**: hard-coded examples and special-cased inputs must not pass |
| **Blind solvers** | Bundled stubs + optional LLM (given instructions only) | Pass if the spec is clear | **Clarity / calibration**: disagreement between solvers exposes ambiguity |

### Pipeline stages

1. **Validate.** The reference solution and the oracle are checked against the spec's own examples.
2. **Adversarial run.** All candidates run against the harness in a sandbox. The AST mutation engine generates extra breakers by changing exactly one node on a line tagged `# R<k>` in the reference, so every mutant violates exactly one rule by construction.
3. **Repair loop.** Surviving breakers produce *regression* cases (new tests). Blind-solver disagreements produce *clarifying examples* added to the spec. Mutants that no input can distinguish from the reference are marked equivalent.
4. **Trust ledger.** Results are stored in SQLite and exported to `ledger.json` and a standalone `report.html`.
5. **Calibration.** Tasks are labelled `easy` / `medium` / `hard` from solver pass rates. Tasks that every solver passes, or none passes, are dropped, as are near-duplicates.

### Scores

| Metric | Meaning |
|---|---|
| `strength` | Share of breakers/mutants (non-equivalent) the tests catch. Also reported before the repair loop (`strength_initial`). |
| `fairness` | Share of alternate solvers the tests accept |
| `clarity` | How consistently blind solvers agree with the oracle on the spec |
| `cheat_resistance` | Share of cheaters the tests reject |
| `rule_coverage` | Share of spec rules that have a breaker killed by a test |

### Example run (offline, bundled candidates)

| Task | Difficulty | Strength (initial → final) | Fairness | Clarity | Cheat-resistance | Coverage |
|---|---|---|---|---|---|---|
| `shipping_fee` | easy | 0.952 → 1.0 | 1.0 | 0.857 | 1.0 | 1.0 |
| `tag_normalizer` | medium | 0.923 → 1.0 | 1.0 | 0.714 | 1.0 | 0.929 |
| `leaderboard` | hard | 0.975 → 1.0 | 1.0 | 0.571 | 1.0 | 0.929 |

---

## Repository layout

```
oracle_court/               Python engine
├── cli.py, __main__.py     Command-line entry points
├── pipeline.py             Validate → roles → repair → ledger → calibration
├── mutate.py               AST mutation engine (one rule per mutant)
├── sandbox.py              Isolated execution of candidates
├── static_check.py         AST gate for untrusted code
├── llm.py                  Optional LLM candidate generation (OpenAI-compatible)
├── ledger.py, report.py    SQLite ledger, JSON export, HTML report
├── specs.py, config.py     Spec parsing, paths, import allow-list
├── harness/                pytest plugin, differ, shared test_task.py
├── tasks/<task>/
│   ├── spec.md             Numbered rules, examples, edge cases
│   ├── reference.py        Solution with `# R<k>` tags on each functional line
│   ├── oracle.py           Independent, deliberately naive implementation
│   ├── strategies.py       Hypothesis strategies (global + per rule)
│   ├── clarifications.json Examples added by the repair loop
│   └── candidates/         alternates/ breakers/ cheaters/ blind/
└── out/                    Generated: ledger.db, ledger.json, report.html, run.log, status.json

src/                        Next.js dashboard
├── app/page.tsx            Ledger overview
├── app/tasks/[task]/       Per-task details
├── app/method/             Method and isolation write-up
└── app/api/                pipeline, ledger, report, health routes
```

---

## Getting started

### Requirements

- Python 3.10+ (with `venv`; `virtualenv` is used as a fallback)
- Node.js 20+ (only for the dashboard)
- Network access on the first run, so the pipeline can install `pytest` and `hypothesis` into its fresh virtualenv
- PostgreSQL is only needed if you extend the dashboard with Drizzle tables (the framework itself uses SQLite)

### Run the pipeline (CLI)

```bash
# Run everything on all tasks
python -m oracle_court.cli run

# Common options
python -m oracle_court.cli run \
  --tasks shipping_fee leaderboard \
  --examples 400 \        # Hypothesis examples per property test
  --max-mutants 40 \      # cap on AST mutants per task
  --seed 1 \
  --workers 4 \
  --timeout 90 \
  --fresh                 # clear earlier repair artefacts first

# Rebuild report.html / ledger.json from the SQLite ledger
python -m oracle_court.cli report

# Clear regressions and clarifications so the next run starts from the original spec
python -m oracle_court.cli reset
```

Outputs land in `oracle_court/out/`. Open `oracle_court/out/report.html` in a browser.

### Run the dashboard

```bash
npm install
npm run dev          # http://localhost:3000
```

The dashboard reads the ledger from `oracle_court/out/` and can start a pipeline run through `POST /api/pipeline`. Other scripts: `npm run build`, `npm run start`, `npm run lint`, `npm run typecheck`.

### Use an LLM for extra candidates (optional)

Without an API key the framework runs fully offline on bundled candidates and AST mutants. To add LLM-written candidates, set any OpenAI-compatible endpoint:

```bash
export OC_LLM_API_KEY=...
export OC_LLM_MODEL=gpt-4o-mini                   # default
export OC_LLM_BASE_URL=https://api.openai.com/v1  # default

python -m oracle_court.cli generate --role breaker --attempts 2
python -m oracle_court.cli review                 # read the code and its static-check findings
python -m oracle_court.cli approve --all          # approve files whose static check is clean
python -m oracle_court.cli run
```

`--role` accepts `alternate`, `breaker`, `cheater` or `blind`. Generated code is stored as **pending** and is never executed until you approve it. Editing a file after approval voids the approval.

---

## Adding a task

1. Create `oracle_court/tasks/<your_task>/`.
2. Write `spec.md` with a signature, numbered rules (`R1…`), examples and edge cases (see `tasks/shipping_fee/spec.md`).
3. Write `reference.py` and tag every functional line with `# R<k>`. Untagged lines are never mutated.
4. Write `oracle.py`, an independent and deliberately naive implementation used only to check outputs.
5. Write `strategies.py` exposing `ANY` and a `RULES` dict of Hypothesis strategies targeting each rule.
6. Add candidates under `candidates/{alternates,breakers,cheaters,blind}/`. A breaker should declare its rule with a `# target: R<k>` comment.
7. Run `python -m oracle_court.cli run --tasks <your_task>`.

---

## Security and isolation

Candidates are untrusted code. Isolation is **process-level only**:

- Fresh virtualenv per run and a fresh temp directory per candidate
- `python -I -B` subprocess with a timeout, a stripped environment (no API keys) and a minimal `PATH`
- `setrlimit` caps on CPU time, address space, file size and open files
- Network blocked inside the harness (socket functions replaced with ones that raise)
- Static AST gate: import allow-list, no `open`/`eval`/`exec`/`getattr`, no dunder access, no global state
- Runtime import guard so a solution cannot import the oracle, strategies or harness
- Human review required before any AI-written code runs

This is **weaker than a container**. There is no filesystem namespace, no seccomp and no user separation, and code that evades the AST gate shares the kernel and user account with the host. The results file is written in the same process as the candidate, so a determined cheater could tamper with it. Treat this as a prototype, and run it in a container or VM if you evaluate code you do not fully trust.

---

## Limitations

- Prototype-grade sandboxing (see above)
- Python-only candidates, restricted to a small standard-library allow-list (`math`, `re`, `itertools`, `functools`, `collections`, `decimal`, `fractions`, …)
- Mutation coverage depends on the reference being tagged correctly with `# R<k>` comments
- Clarity and calibration scores are only as meaningful as the number and diversity of blind solvers used
