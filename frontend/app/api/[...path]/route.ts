import { NextRequest } from "next/server";

// Runtime proxy: forwards /api/* to the backend, reading BACKEND_INTERNAL_URL at
// REQUEST time (not build time). This keeps the backend URL configurable per
// environment (Docker: http://backend:8000) and means the browser/phone only
// ever talk to the frontend origin. PII never transits a third party.
export const dynamic = "force-dynamic";

const BACKEND = process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";

async function proxy(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  const target = `${BACKEND}/${path.join("/")}${req.nextUrl.search}`;

  const headers = new Headers(req.headers);
  headers.delete("host");
  headers.delete("connection");

  const init: RequestInit = { method: req.method, headers, redirect: "manual" };
  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = await req.arrayBuffer();
  }

  let res: Response;
  try {
    res = await fetch(target, init);
  } catch (e) {
    return Response.json({ detail: `Backend unreachable: ${String(e)}` }, { status: 502 });
  }

  const respHeaders = new Headers(res.headers);
  respHeaders.delete("content-encoding");
  respHeaders.delete("content-length");
  respHeaders.delete("transfer-encoding");
  return new Response(res.body, { status: res.status, headers: respHeaders });
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
export const OPTIONS = proxy;
