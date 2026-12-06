import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { OUT_DIR, readStatus } from "@/lib/ledger";

export const dynamic = "force-dynamic";

export async function GET() {
  return NextResponse.json(readStatus(true));
}

function clamp(value: unknown, min: number, max: number, fallback: number): number {
  const n = Number(value);
  return Number.isFinite(n) ? Math.min(max, Math.max(min, Math.round(n))) : fallback;
}

export async function POST(request: Request) {
  if (readStatus().state === "running") {
    return NextResponse.json({ error: "A pipeline run is already in progress." }, { status: 409 });
  }
  const body = (await request.json().catch(() => ({}))) as Record<string, unknown>;
  const examples = clamp(body.examples, 20, 2000, 400);
  const maxMutants = clamp(body.maxMutants, 0, 80, 40);
  const args = ["-m", "oracle_court", "run", "--examples", String(examples), "--max-mutants", String(maxMutants)];
  if (body.fresh) args.push("--fresh");

  fs.mkdirSync(OUT_DIR, { recursive: true });
  const logFd = fs.openSync(path.join(OUT_DIR, "run.log"), "w");
  fs.writeFileSync(
    path.join(OUT_DIR, "status.json"),
    JSON.stringify({ state: "running", stage: "starting", done: 0, total: 3, started: new Date().toTimeString().slice(0, 8) }),
  );

  // The pipeline parent only receives what it needs. Sandboxed children get an even smaller environment.
  const env: Record<string, string> = {
    PATH: process.env.PATH ?? "/usr/local/bin:/usr/bin:/bin",
    HOME: process.env.HOME ?? "/tmp",
    LANG: "C.UTF-8",
    PYTHONUNBUFFERED: "1",
  };
  for (const [key, value] of Object.entries(process.env)) {
    if (key.startsWith("OC_LLM_") && value !== undefined) env[key] = value;
  }
  const child = spawn("python3", args, {
    cwd: process.cwd(),
    detached: true,
    stdio: ["ignore", logFd, logFd],
    env: env as unknown as NodeJS.ProcessEnv,
  });
  child.on("error", (err) => {
    fs.writeFileSync(path.join(OUT_DIR, "status.json"), JSON.stringify({ state: "failed", error: String(err) }));
  });
  child.unref();
  if (child.pid) {
    fs.writeFileSync(
      path.join(OUT_DIR, "status.json"),
      JSON.stringify({ state: "running", stage: "starting", done: 0, total: 3, pid: child.pid, started: new Date().toTimeString().slice(0, 8) }),
    );
  }
  return NextResponse.json({ started: true, args });
}
