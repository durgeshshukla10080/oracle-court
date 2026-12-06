import Link from "next/link";
import RunPanel from "@/components/RunPanel";
import { Badge, ScoreBar } from "@/components/ScoreBar";
import { SCORE_META, pct, readLedger, type TaskLedger } from "@/lib/ledger";

export const dynamic = "force-dynamic";

const STAGES = [
  ["Spec", "Numbered rules R1..Rn, examples, edge cases"],
  ["Reference + oracle", "Two independent implementations"],
  ["Hypothesis tests", "Solution vs oracle on thousands of inputs"],
  ["Adversaries", "Alternates, breakers, cheaters, blind solvers"],
  ["Repair loop", "Clarify rules, close test gaps, re-validate"],
  ["Ledger", "SQLite scores + static HTML report"],
];

function roleStats(t: TaskLedger) {
  const count = (role: string, pred: (c: TaskLedger["candidates"][number]) => boolean) =>
    t.candidates.filter((c) => c.role === role && c.outcome !== "rejected" && !c.equivalent).filter(pred).length;
  const total = (role: string) => t.candidates.filter((c) => c.role === role && c.outcome !== "rejected" && !c.equivalent).length;
  return [
    { label: "breakers killed", a: count("breaker", (c) => c.outcome !== "pass"), b: total("breaker") },
    { label: "alternates pass", a: count("alternate", (c) => c.outcome === "pass"), b: total("alternate") },
    { label: "cheaters caught", a: count("cheater", (c) => c.outcome !== "pass"), b: total("cheater") },
    { label: "blind solvers pass", a: count("blind", (c) => c.outcome === "pass"), b: total("blind") },
  ];
}

export default function HomePage() {
  const data = readLedger();
  const kept = data?.tasks.filter((t) => t.status === "validated") ?? [];
  const avg = (key: (typeof SCORE_META)[number]["key"]) => {
    const vals = kept.map((t) => t[key]).filter((v): v is number => v !== null);
    return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
  };

  return (
    <main className="mx-auto max-w-6xl px-6 pb-12 pt-10">
      <section className="grid gap-8 lg:grid-cols-[1.4fr_1fr]">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-800">Trust ledger for coding tasks</p>
          <h1 className="mt-3 font-serif text-5xl font-bold leading-[1.05] tracking-tight text-stone-950">
            Put every task on trial before it judges a model.
          </h1>
          <p className="mt-5 max-w-xl text-lg text-stone-700">
            Each task is a spec of numbered rules. Hypothesis compares solutions against an independent oracle, while breakers, cheaters,
            alternates and blind solvers try to prove the tests wrong. Every run is a plain Python process: no Docker.
          </p>
          <div className="mt-6 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
            <strong>Weaker than a container.</strong> A fresh temp dir, a clean virtualenv, a stripped environment, rlimits, a socket-blocking
            pytest plugin and a static AST gate protect the host, but candidates still share the kernel and user account. Fine for a
            prototype; read AI-written code before the first run.
          </div>
        </div>
        <RunPanel />
      </section>

      <section className="mt-12">
        <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          {STAGES.map(([title, text], i) => (
            <li key={title} className="rounded-xl border border-stone-300 bg-white/60 p-3">
              <div className="font-mono text-xs text-amber-800">0{i + 1}</div>
              <div className="mt-1 text-sm font-semibold text-stone-900">{title}</div>
              <div className="mt-1 text-xs text-stone-600">{text}</div>
            </li>
          ))}
        </ol>
      </section>

      {!data || !data.run ? (
        <section className="mt-12 rounded-2xl border border-dashed border-stone-400 p-10 text-center text-stone-600">
          No session recorded yet. Press <strong>Run the pipeline</strong> to build the first ledger entries.
        </section>
      ) : (
        <>
          <section className="mt-12">
            <div className="flex flex-wrap items-end justify-between gap-2">
              <h2 className="font-serif text-2xl font-bold">Session #{data.run.id}</h2>
              <p className="text-xs text-stone-500">
                {data.run.started_at} | {data.run.examples} Hypothesis examples per test | seed {data.run.seed} | {data.run.environment} | LLM: {data.run.llm}
              </p>
            </div>
            <div className="mt-4 grid gap-4 rounded-2xl border border-stone-300 bg-white/70 p-5 sm:grid-cols-2 lg:grid-cols-5">
              {SCORE_META.map((m) => (
                <ScoreBar key={m.key} label={m.label} hint={m.hint} value={avg(m.key)} />
              ))}
            </div>
          </section>

          <section className="mt-10 grid gap-5 lg:grid-cols-3">
            {data.tasks.map((t) => (
              <Link
                key={t.task}
                href={`/tasks/${t.task}`}
                className="group flex flex-col rounded-2xl border border-stone-300 bg-white/80 p-5 transition hover:-translate-y-0.5 hover:border-stone-500 hover:shadow-md"
              >
                <div className="flex flex-wrap items-center gap-2">
                  {t.difficulty ? (
                    <Badge tone={t.difficulty === "easy" ? "green" : t.difficulty === "medium" ? "amber" : "red"}>{t.difficulty}</Badge>
                  ) : null}
                  {t.status === "invalid" ? <Badge tone="red">invalid</Badge> : t.kept ? <Badge tone="green">kept</Badge> : <Badge tone="red">dropped</Badge>}
                  <span className="ml-auto font-mono text-xs text-stone-500">{t.details.spec_examples ?? 0} examples</span>
                </div>
                <h3 className="mt-3 font-serif text-xl font-bold text-stone-950 group-hover:underline">{t.title}</h3>
                <code className="mt-1 block truncate text-xs text-stone-600">{t.details.signature ?? t.func}</code>
                <div className="mt-4 space-y-3">
                  {SCORE_META.map((m) => (
                    <ScoreBar key={m.key} label={m.label} value={t[m.key]} hint={m.hint} initial={m.key === "strength" ? t.strength_initial : undefined} />
                  ))}
                </div>
                <dl className="mt-4 grid grid-cols-2 gap-x-3 gap-y-1 border-t border-stone-200 pt-3 text-xs text-stone-600">
                  {roleStats(t).map((s) => (
                    <div key={s.label} className="flex justify-between">
                      <dt>{s.label}</dt>
                      <dd className="font-mono text-stone-900">
                        {s.a}/{s.b}
                      </dd>
                    </div>
                  ))}
                </dl>
                <p className="mt-3 text-xs text-stone-500">{t.calibration_note}</p>
                {t.repairs.length > 0 ? <p className="mt-1 text-xs font-medium text-amber-800">{t.repairs.length} repair log entries</p> : null}
              </Link>
            ))}
          </section>

          {data.history.length > 1 ? (
            <section className="mt-10 rounded-2xl border border-stone-300 bg-white/70 p-5">
              <h2 className="font-serif text-xl font-bold">History</h2>
              <table className="mt-3 w-full text-left text-sm">
                <thead className="text-xs uppercase tracking-wider text-stone-500">
                  <tr>
                    <th className="py-1">Run</th>
                    <th>Started</th>
                    <th>State</th>
                    <th>Strength</th>
                    <th>Fairness</th>
                    <th>Clarity</th>
                    <th>Cheat res.</th>
                    <th>Coverage</th>
                  </tr>
                </thead>
                <tbody className="font-mono text-xs">
                  {data.history.map((h) => (
                    <tr key={h.id} className="border-t border-stone-200">
                      <td className="py-1">#{h.id}</td>
                      <td>{h.started_at}</td>
                      <td>{h.state}</td>
                      <td>{pct(h.s)}</td>
                      <td>{pct(h.f)}</td>
                      <td>{pct(h.c)}</td>
                      <td>{pct(h.x)}</td>
                      <td>{pct(h.v)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          ) : null}
        </>
      )}
    </main>
  );
}
