import { load, save } from "./offlineDb";
const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export type Result<T> = { data: T; cachedAt: string | null };

export async function api<T>(path: string, body?: unknown): Promise<Result<T>> {
  let res: Response | undefined;
  try {
    res = await fetch(BASE + path, body === undefined ? { signal: AbortSignal.timeout(20000) } :
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch { /* offline or unreachable */ }
  if (res?.ok) {
    const data = (await res.json()) as T;
    if (body === undefined) await save(path, { data, at: new Date().toISOString() });
    return { data, cachedAt: null };
  }
  if (body === undefined && (!res || res.status >= 500)) {
    const hit = await load<{ data: T; at: string }>(path);
    if (hit) return { data: hit.data, cachedAt: hit.at };
  }
  const detail = res ? (await res.json().catch(() => null))?.detail : null;
  throw new Error(typeof detail === "string" ? detail : "Could not reach the server");
}
