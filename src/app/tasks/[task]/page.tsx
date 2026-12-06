import Link from "next/link";
import { notFound } from "next/navigation";
import { Badge, ScoreBar } from "@/components/ScoreBar";
import { SCORE_META, readLedger, type Candidate } from "@/lib/ledger";

export const dynamic = "force-dynamic";

const ROLES: { key: Candidate["role"]; title: string; blurb: string }[] = [
  { key: "alternate", title: "Alternate solvers", blurb: "Correct but written differently. They must pass." },
  { key: "breaker", title: "Breakers", blurb: "Each violates exactly one rule (hand-written / LLM / AST mutation). They must fail." },
  { key: "cheater", title: "Cheaters", blurb: "Hard-code the examples or special-case inputs. They must fail." },
  { key: "blind", title: "Blind solvers", blurb: "Saw only the instructions. Disagreement exposes an ambiguous rule." },
];

function outcomeTone(c: Candidate): "green" | "red" | "amber" | "stone" {
  if (c.outcome === "rejected") return "amber";
  if (c.equivalent) return "stone";
  if (c.verdict === "violation") return "red";
  if (c.verdict === "info") return c.outcome === "pass" ? "green" : "amber";
  return "green";
}

function CandidateTable({ items }: { items: Candidate[] }) {
  return (
    <table className="w-full text-left text-sm">
      <thead className="text-xs uppercase tracking-wider text-stone-500">
        <tr>
          <th className="py-1">Candidate</th>
          <th>Origin</th>
          <th>Target</th>
          <th>Outcome</th>
          <th>Failing rules</th>
          <th>Note</th>
        </tr>
      </thead>
      <tbody>
        {items.map((c) => (
          <tr key={c.name} className="border-t border-stone-200 align-top">
            <td className="py-1.5 pr-2">
              <code className="text-xs">{c.name}</code>
              {c.detail ? (
                <details className="mt-1">
                  <summary className="cursor-pointer text-xs text-stone-500">failure detail</summary>
                  <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap rounded bg-stone-100 p-2 text-[11px] text-stone-700">{c.detail}</pre>
                </details>
              ) : null}
            </td>
            <td className="pr-2 text-xs text-stone-600">{c.origin}</td>
            <td className="pr-2 font-mono text-xs">{c.target_rule ? `R${c.target_rule}` : "-"}</td>
            <td className="pr-2">
              <Badge tone={outcomeTone(c)}>{c.equivalent ? "equivalent" : c.outcome}</Badge>
            </td>
            <td className="pr-2 font-mono text-xs">{c.failing_rules.map((r) => `R${r}`).join(", ") || "-"}</td>
            <td className="text-xs text-stone-600">{c.equivalent ? "no input distinguishes it from the oracle" : c.description}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default async function TaskPage({ params }: { params: Promise<{ task: string }> }) {
  const { task } = await params;
  const t = readLedger()?.tasks.find((x) => x.task === task);
  if (!t) notFound();
  const d = t.details;
  const ambiguous = new Set(d.ambiguous_rules ?? []);

  return (
    <main className="mx-auto max-w-6xl px-6 pb-12 pt-8">
      <Link href="/" className="text-sm text-stone-600 hover:text-stone-950">
        &larr; Back to the ledger
      </Link>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {t.difficulty ? <Badge tone={t.difficulty === "easy" ? "green" : t.difficulty === "medium" ? "amber" : "red"}>{t.difficulty}</Badge> : null}
        <Badge tone={t.kept ? "green" : "red"}>{t.status === "invalid" ? "invalid" : t.kept ? "kept" : "dropped"}</Badge>
      </div>
      <h1 className="mt-2 font-serif text-4xl font-bold tracking-tight">{t.title}</h1>
      <code className="mt-1 block text-sm text-stone-600">{d.signature ?? t.func}</code>
      <p className="mt-2 text-sm text-stone-600">{t.calibration_note}</p>
      {d.error ? <p className="mt-3 rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{d.error}</p> : null}

      <section className="mt-6 grid gap-4 rounded-2xl border border-stone-300 bg-white/70 p-5 sm:grid-cols-2 lg:grid-cols-5">
        {SCORE_META.map((m) => (
          <ScoreBar key={m.key} label={m.label} hint={m.hint} value={t[m.key]} initial={m.key === "strength" ? t.strength_initial : undefined} />
        ))}
      </section>

      {d.rules ? (
        <section className="mt-8">
          <h2 className="font-serif text-2xl font-bold">Rules and their verdicts</h2>
          <ul className="mt-3 divide-y divide-stone-200 rounded-2xl border border-stone-300 bg-white/70">
            {d.rules.map((r) => {
              const targeted = t.candidates.filter((c) => c.role === "breaker" && c.target_rule === r.id && c.outcome !== "rejected" && !c.equivalent);
              const killed = targeted.filter((c) => c.outcome !== "pass").length;
              return (
                <li key={r.id} className="flex flex-wrap items-start gap-3 p-3 text-sm">
                  <span className="w-9 shrink-0 font-mono font-bold text-amber-800">R{r.id}</span>
                  <span className="min-w-0 flex-1 text-stone-800">{r.text}</span>
                  <span className="flex gap-1">
                    <Badge tone={targeted.length === 0 ? "stone" : killed === targeted.length ? "green" : "red"}>
                      {targeted.length ? `${killed}/${targeted.length} breakers killed` : "no breakers"}
                    </Badge>
                    {ambiguous.has(r.id) ? <Badge tone="amber">ambiguous</Badge> : null}
                  </span>
                </li>
              );
            })}
          </ul>
        </section>
      ) : null}

      {t.repairs.length > 0 ? (
        <section className="mt-8">
          <h2 className="font-serif text-2xl font-bold">Repair log</h2>
          <p className="mt-1 text-sm text-stone-600">
            A surviving breaker means a test gap (add a test). A failing alternate means the spec or tests are too strict (clarify). A disagreeing
            blind solver means an ambiguous rule (add a clarifying example). Every change is re-validated and logged.
          </p>
          <ol className="mt-3 space-y-2">
            {t.repairs.map((r) => (
              <li key={r.id} className="rounded-xl border border-stone-300 bg-white/70 p-3 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={r.kind === "gap" ? "red" : r.kind === "ambiguous" ? "amber" : r.kind === "revalidate" ? "blue" : "stone"}>{r.kind}</Badge>
                  <code className="text-xs">{r.target}</code>
                  {r.rule ? <span className="font-mono text-xs text-stone-500">R{r.rule}</span> : null}
                  <span className="text-xs font-semibold text-stone-800">{r.action}</span>
                  <span className="ml-auto text-xs text-stone-500">
                    {r.before ? `${r.before} -> ${r.after ?? "?"} | ` : ""}
                    {r.status} | {r.ts}
                  </span>
                </div>
                <p className="mt-1 break-words text-xs text-stone-600">{r.detail}</p>
              </li>
            ))}
          </ol>
        </section>
      ) : null}

      {d.clarification_items && d.clarification_items.length > 0 ? (
        <section className="mt-8">
          <h2 className="font-serif text-xl font-bold">Clarifying examples added to the instructions</h2>
          <ul className="mt-2 space-y-1 text-sm">
            {d.clarification_items.map((c, i) => (
              <li key={i} className="rounded-lg bg-white/70 px-3 py-2 font-mono text-xs">
                <span className="text-amber-800">R{c.rule}</span> {c.call} {c.op} {c.expected} <span className="text-stone-500">- {c.note}</span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {d.regression_items && d.regression_items.length > 0 ? (
        <section className="mt-6">
          <h2 className="font-serif text-xl font-bold">Regression inputs added to the hidden tests</h2>
          <ul className="mt-2 space-y-1 text-sm">
            {d.regression_items.map((c, i) => (
              <li key={i} className="rounded-lg bg-white/70 px-3 py-2 font-mono text-xs">
                <span className="text-amber-800">R{c.rule}</span> {c.args} <span className="text-stone-500">- {c.note}</span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {ROLES.map((role) => {
        const items = t.candidates.filter((c) => c.role === role.key);
        if (items.length === 0) return null;
        const ast = items.filter((c) => c.origin === "ast");
        const rest = items.filter((c) => c.origin !== "ast");
        return (
          <section key={role.key} className="mt-8">
            <h2 className="font-serif text-2xl font-bold">{role.title}</h2>
            <p className="text-sm text-stone-600">{role.blurb}</p>
            <div className="mt-3 overflow-x-auto rounded-2xl border border-stone-300 bg-white/70 p-3">
              {rest.length > 0 ? <CandidateTable items={rest} /> : null}
              {ast.length > 0 ? (
                <details className="mt-3" open={rest.length === 0}>
                  <summary className="cursor-pointer text-sm font-semibold text-stone-800">{ast.length} AST mutants of the reference</summary>
                  <div className="mt-2">
                    <CandidateTable items={ast} />
                  </div>
                </details>
              ) : null}
            </div>
          </section>
        );
      })}

      {d.calibration ? (
        <section className="mt-8">
          <h2 className="font-serif text-2xl font-bold">Calibration</h2>
          <div className="mt-3 flex flex-wrap gap-3">
            {t.calibration.map((c) => (
              <div key={c.model} className="rounded-xl border border-stone-300 bg-white/70 px-4 py-2 text-sm">
                <div className="font-mono text-xs text-stone-500">{c.model}</div>
                <div className="font-semibold">
                  {c.passes}/{c.attempts} attempts pass
                </div>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {d.instructions ? (
        <section className="mt-8">
          <h2 className="font-serif text-2xl font-bold">Instructions given to blind solvers</h2>
          <pre className="mt-3 max-h-96 overflow-auto whitespace-pre-wrap rounded-2xl border border-stone-300 bg-white/70 p-4 text-xs text-stone-800">{d.instructions}</pre>
        </section>
      ) : null}
    </main>
  );
}
