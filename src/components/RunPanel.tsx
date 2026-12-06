"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

type Status = {
  state: "idle" | "running" | "done" | "failed";
  stage?: string;
  task?: string | null;
  done?: number;
  total?: number;
  error?: string;
  log?: string[];
};

export default function RunPanel() {
  const router = useRouter();
  const [status, setStatus] = useState<Status>({ state: "idle" });
  const [examples, setExamples] = useState(400);
  const [maxMutants, setMaxMutants] = useState(40);
  const [fresh, setFresh] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const wasRunning = useRef(false);

  const poll = useCallback(async () => {
    try {
      const res = await fetch("/api/pipeline", { cache: "no-store" });
      const next = (await res.json()) as Status;
      setStatus(next);
      if (wasRunning.current && next.state !== "running") router.refresh();
      wasRunning.current = next.state === "running";
    } catch {
      /* ignore transient errors */
    }
  }, [router]);

  useEffect(() => {
    const first = setTimeout(poll, 0);
    const timer = setInterval(poll, 2000);
    return () => {
      clearTimeout(first);
      clearInterval(timer);
    };
  }, [poll]);

  async function start() {
    setError(null);
    const res = await fetch("/api/pipeline", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ examples, maxMutants, fresh }),
    });
    if (!res.ok) setError(((await res.json()) as { error?: string }).error ?? "Could not start the run");
    wasRunning.current = true;
    poll();
  }

  const running = status.state === "running";
  const progress = status.total ? Math.round(((status.done ?? 0) / status.total) * 100) : 0;

  return (
    <div className="rounded-2xl border border-stone-300 bg-white/80 p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="font-serif text-lg font-semibold text-stone-900">Hold a session</h2>
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-medium ${
            running ? "bg-amber-100 text-amber-800" : status.state === "failed" ? "bg-rose-100 text-rose-800" : "bg-stone-200 text-stone-700"
          }`}
        >
          {running ? "in session" : status.state}
        </span>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
        <label className="block">
          <span className="text-xs uppercase tracking-wider text-stone-500">Examples / test</span>
          <input
            type="number"
            min={20}
            max={2000}
            value={examples}
            disabled={running}
            onChange={(e) => setExamples(Number(e.target.value))}
            className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-2 py-1.5 font-mono"
          />
        </label>
        <label className="block">
          <span className="text-xs uppercase tracking-wider text-stone-500">AST mutants / task</span>
          <input
            type="number"
            min={0}
            max={80}
            value={maxMutants}
            disabled={running}
            onChange={(e) => setMaxMutants(Number(e.target.value))}
            className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-2 py-1.5 font-mono"
          />
        </label>
      </div>
      <label className="mt-3 flex items-center gap-2 text-sm text-stone-700">
        <input type="checkbox" checked={fresh} disabled={running} onChange={(e) => setFresh(e.target.checked)} />
        Start from the original specs (clear earlier repairs)
      </label>
      <button
        onClick={start}
        disabled={running}
        className="mt-4 w-full rounded-xl bg-stone-900 px-4 py-2.5 text-sm font-semibold text-stone-50 transition hover:bg-stone-700 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {running ? "Pipeline running..." : "Run the pipeline"}
      </button>
      {error ? <p className="mt-2 text-sm text-rose-700">{error}</p> : null}
      {running ? (
        <div className="mt-4">
          <div className="flex justify-between text-xs text-stone-600">
            <span>
              {status.stage}
              {status.task ? ` - ${status.task}` : ""}
            </span>
            <span>
              {status.done ?? 0}/{status.total ?? 0} tasks
            </span>
          </div>
          <div className="mt-1 h-2 overflow-hidden rounded-full bg-stone-200">
            <div className="h-full bg-amber-600 transition-all" style={{ width: `${progress}%` }} />
          </div>
        </div>
      ) : null}
      {status.state === "failed" && status.error ? <p className="mt-3 rounded-lg bg-rose-50 p-2 text-xs text-rose-800">{status.error}</p> : null}
      {status.log && status.log.length > 0 ? (
        <pre className="mt-4 max-h-44 overflow-auto rounded-lg bg-stone-900 p-3 text-[11px] leading-relaxed text-stone-200">{status.log.join("\n")}</pre>
      ) : null}
    </div>
  );
}
