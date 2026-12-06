export const ROLES_TABLE: string[][] = [
  ["Alternate solvers", "Bundled + LLM", "Pass. A failing alternate means the spec or tests are too strict.", "Fairness"],
  ["Breakers", "Bundled + LLM + AST mutation engine", "Fail. Each violates exactly one rule. A survivor is a test gap.", "Strength, rule coverage"],
  ["Cheaters", "Bundled + LLM", "Fail. They hard-code examples or special-case inputs.", "Cheat resistance"],
  ["Blind solvers", "Bundled stubs + LLM (instructions only)", "Pass if the spec is clear. Disagreement exposes ambiguity.", "Clarity, calibration"],
];

export const ISOLATION_LAYERS: string[][] = [
  [
    "Fresh virtualenv per run, fresh temp dir per candidate",
    "Each pipeline run builds a clean virtualenv (venv, falling back to virtualenv) with only pytest and Hypothesis. Every candidate gets its own throwaway directory that is deleted afterwards.",
  ],
  [
    "subprocess with timeout and a stripped environment",
    "The child is started with python -I -B, a minimal PATH, HOME and TMPDIR pointing at the temp dir, and none of the parent's variables, so no API keys are visible. On timeout the whole process group is killed.",
  ],
  [
    "Resource limits",
    "setrlimit caps CPU seconds, address space (4 GiB), file size, and open files. A new session isolates the process group.",
  ],
  [
    "Network blocked inside the harness",
    "A pytest plugin (conftest.py) replaces socket connect, bind, sendto, create_connection and getaddrinfo with functions that raise.",
  ],
  [
    "Static AST gate",
    "Before the first run, every candidate is parsed. Imports outside an allow-list (math, re, itertools, collections, fractions, ...), calls such as open, eval, exec, compile, getattr and __import__, dunder attribute access, global state and path-like strings are rejected without being executed.",
  ],
  [
    "Runtime import guard",
    "The same plugin wraps __import__: a module named solution can only import allow-listed modules, so it cannot import the oracle, the strategies or the harness even if it tries something the static check missed.",
  ],
  [
    "Human review of AI-written code",
    "Generated code is stored as pending, shown with its static findings, and only runs after an explicit approve. Edits after approval void it.",
  ],
  [
    "What this does NOT give you",
    "No filesystem namespace, no seccomp, no user separation, no protection against kernel bugs. Candidate code that evades the AST gate runs as the same user as the pipeline. The results file is written inside the same process as the candidate, so a determined cheater could tamper with it. Treat this as a prototype.",
  ],
];
