import fs from "node:fs";
import path from "node:path";
import { OUT_DIR } from "@/lib/ledger";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const html = fs.readFileSync(path.join(OUT_DIR, "report.html"), "utf8");
    return new Response(html, { headers: { "content-type": "text/html; charset=utf-8" } });
  } catch {
    return new Response("<h1>No report yet</h1><p>Run the pipeline first.</p>", {
      status: 404,
      headers: { "content-type": "text/html; charset=utf-8" },
    });
  }
}
