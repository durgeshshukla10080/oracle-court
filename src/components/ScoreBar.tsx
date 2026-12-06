import { pct } from "@/lib/ledger";

export function ScoreBar({ label, value, hint, initial }: { label: string; value: number | null; hint?: string; initial?: number | null }) {
  const width = value === null ? 0 : Math.round(value * 100);
  const tone = value === null ? "bg-stone-300" : value >= 0.9 ? "bg-emerald-700" : value >= 0.7 ? "bg-amber-600" : "bg-rose-700";
  return (
    <div title={hint}>
      <div className="flex items-baseline justify-between text-xs">
        <span className="font-medium uppercase tracking-wider text-stone-600">{label}</span>
        <span className="font-mono text-stone-900">
          {pct(value)}
          {initial !== undefined && initial !== null && value !== null && initial < value ? (
            <span className="ml-1 text-stone-400">({pct(initial)} before repair)</span>
          ) : null}
        </span>
      </div>
      <div className="mt-1 h-2 overflow-hidden rounded-full bg-stone-200">
        <div className={`h-full rounded-full ${tone}`} style={{ width: `${width}%` }} />
      </div>
    </div>
  );
}

export function Badge({ children, tone = "stone" }: { children: React.ReactNode; tone?: "stone" | "green" | "amber" | "red" | "blue" }) {
  const tones = {
    stone: "bg-stone-200 text-stone-700",
    green: "bg-emerald-100 text-emerald-800",
    amber: "bg-amber-100 text-amber-800",
    red: "bg-rose-100 text-rose-800",
    blue: "bg-sky-100 text-sky-800",
  };
  return <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
}
