import { ISOLATION_LAYERS, ROLES_TABLE } from "./content";

export const metadata = { title: "Method & sandbox - Oracle Court" };

export default function MethodPage() {
  return (
    <main className="mx-auto max-w-4xl px-6 pb-14 pt-10">
      <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-800">Technical explanation</p>
      <h1 className="mt-2 font-serif text-4xl font-bold tracking-tight">Oracle Court without Docker</h1>
      <p className="mt-4 text-lg text-stone-700">
        The idea is a trial for coding tasks. Each task must prove that its tests accept every correct implementation, reject every one-rule
        violation, resist cheating, and can be understood from the instructions alone. Every candidate runs in its own plain Python process.
      </p>

      <div className="mt-6 rounded-xl border border-amber-400 bg-amber-50 p-5 text-amber-950">
        <h2 className="font-serif text-xl font-bold">Read this first: weaker isolation than a container</h2>
        <p className="mt-2 text-sm">
          A subprocess is not a security boundary. A determined piece of code that gets past the static check can use the same kernel, the same
          user account and (in principle) the same filesystem as the host. The layers below make accidents and lazy attacks hard, which is fine
          for a prototype running bundled or reviewed code. For untrusted code at scale, use containers or microVMs. That is why AI-written
          code is quarantined, statically checked and must be read and approved before its first run.
        </p>
      </div>

      <h2 className="mt-10 font-serif text-2xl font-bold">Pipeline</h2>
      <ol className="mt-3 list-decimal space-y-3 pl-5 text-stone-800">
        <li>
          <strong>Structured spec.</strong> <code>tasks/&lt;task&gt;/spec.md</code> holds numbered rules (R1, R2, ...), executable examples and edge
          cases, each tagged with the rule it illustrates. The instructions given to solvers, the example tests and the oracle check all come from or
          are checked against this one file.
        </li>
        <li>
          <strong>Reference solution.</strong> Written once. Every functional line carries a <code># R&lt;k&gt;</code> tag so the mutation engine knows
          which rule a change violates.
        </li>
        <li>
          <strong>Independent oracle.</strong> A separate, deliberately naive implementation (loops, Fractions, explicit counting). It is used only to
          check outputs. Stage 0 requires both reference and oracle to satisfy the spec before anything else runs.
        </li>
        <li>
          <strong>Property-based tests.</strong> One generic pytest module. For each rule there is a Hypothesis test over rule-focused inputs plus a
          general one, all comparing solution and oracle. Hard-coded answers fail because the inputs are generated, not fixed.
        </li>
        <li>
          <strong>Adversarial roles.</strong> Each candidate runs in its own process with a timeout (table below).
        </li>
        <li>
          <strong>Repair loop.</strong> A surviving breaker triggers a differential search (<code>hypothesis.find</code> between the survivor and the
          oracle). If a distinguishing input exists, it is added as a regression test, then the reference and every alternate are re-run (a new test
          that rejects a valid solution is reverted) and the breaker is re-validated. If none exists the mutant is logged as equivalent. A failing
          alternate is flagged for a human to clarify the rule. A blind solver that violates a rule gets a clarifying example added to the
          instructions. Every step lands in the repairs table.
        </li>
        <li>
          <strong>Trust ledger.</strong> Per task: strength, fairness, clarity, cheat resistance and rule coverage in SQLite
          (<code>oracle_court/out/ledger.db</code>), exported as JSON for this UI and as a static HTML report.
        </li>
        <li>
          <strong>Calibration.</strong> Blind-solver attempts are grouped per model (<code>model__n.py</code>). The pass rate labels a task easy
          (at least 75%), hard (at most 25%) or medium. Tasks that every attempt or no attempt solves are dropped, as are near-duplicate specs.
        </li>
      </ol>

      <h2 className="mt-10 font-serif text-2xl font-bold">Adversarial roles</h2>
      <div className="mt-3 overflow-x-auto rounded-2xl border border-stone-300 bg-white/70">
        <table className="w-full text-left text-sm">
          <thead className="bg-stone-200/70 text-xs uppercase tracking-wider text-stone-600">
            <tr>
              <th className="p-3">Role</th>
              <th className="p-3">Source</th>
              <th className="p-3">Must</th>
              <th className="p-3">Feeds</th>
            </tr>
          </thead>
          <tbody>
            {ROLES_TABLE.map((r) => (
              <tr key={r[0]} className="border-t border-stone-200 align-top">
                {r.map((cell, i) => (
                  <td key={i} className={`p-3 ${i === 0 ? "font-semibold" : "text-stone-700"}`}>
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 className="mt-10 font-serif text-2xl font-bold">Running solutions safely without Docker</h2>
      <ul className="mt-3 space-y-3">
        {ISOLATION_LAYERS.map(([title, text]) => (
          <li key={title} className="rounded-xl border border-stone-300 bg-white/70 p-4">
            <div className="font-semibold">{title}</div>
            <p className="mt-1 text-sm text-stone-700">{text}</p>
          </li>
        ))}
      </ul>

      <h2 className="mt-10 font-serif text-2xl font-bold">AST mutation engine</h2>
      <p className="mt-2 text-stone-800">
        Mutants come from the reference solution. The engine walks the AST and applies one change per mutant: comparison swaps (<code>&gt;</code> to{" "}
        <code>&gt;=</code>), arithmetic swaps, integer constants plus or minus one, boolean flips, negated conditions, dropped <code>not</code>,{" "}
        <code>min</code>/<code>max</code> swaps and string-method swaps (<code>strip</code> to <code>lstrip</code>). Only nodes on a line tagged{" "}
        <code># R&lt;k&gt;</code> are mutated, so each mutant violates exactly one rule by construction, and mutants are chosen round-robin across rules.
        Unkillable mutants are expected: the repair loop tries to find an input that separates them from the oracle and otherwise labels them
        equivalent (for example <code>weight &gt; 1000</code> vs <code>&gt;=</code>, where both give the same fee at 1000 g).
      </p>

      <h2 className="mt-10 font-serif text-2xl font-bold">LLM-written candidates</h2>
      <p className="mt-2 text-stone-800">
        Set <code>OC_LLM_API_KEY</code> (and optionally <code>OC_LLM_BASE_URL</code>, <code>OC_LLM_MODEL</code>) for any OpenAI-compatible API. The key
        stays in the pipeline parent; sandboxed children never see it. Generation writes files to <code>tasks/&lt;task&gt;/generated/</code> as{" "}
        <em>pending</em>. Nothing runs until you read it and approve it, and an edit after approval invalidates the approval (hash check).
      </p>
      <pre className="mt-3 overflow-x-auto rounded-xl bg-stone-900 p-4 text-xs leading-relaxed text-stone-100">{`python -m oracle_court.cli generate --role breaker --models gpt-4o-mini
python -m oracle_court.cli generate --role blind --models modelA,modelB --attempts 3
python -m oracle_court.cli review          # prints the code + static findings
python -m oracle_court.cli approve --all   # only after reading it
python -m oracle_court.cli run --examples 1000 --max-mutants 60 --fresh`}</pre>

      <h2 className="mt-10 font-serif text-2xl font-bold">Offline mode</h2>
      <p className="mt-2 text-stone-800">
        Without an API key the bundled stand-ins play the LLM roles: hand-written breakers, alternates, cheaters and four blind-solver
        attempts from two stub models per task. They are labelled <em>bundled</em> in the ledger. The calibration numbers in offline mode are therefore
        illustrative, not a measurement of real models.
      </p>
    </main>
  );
}
