import { NextResponse } from "next/server";
import { readLedger } from "@/lib/ledger";

export const dynamic = "force-dynamic";

export async function GET() {
  const data = readLedger();
  return NextResponse.json(data ?? { run: null, tasks: [], history: [] });
}
