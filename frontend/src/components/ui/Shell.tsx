"use client";
import Link from "next/link";
import { createContext, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { load, save } from "@/lib/offlineDb";

type Saved = { id: string; name: string };
type Ctx = { plot?: Saved; addPlot: (p: Saved) => Promise<void>; lowData: boolean };
const C = createContext<Ctx>({ addPlot: async () => {}, lowData: false });
export const useShell = () => useContext(C);

export function useApi<T>(suffix: string, version = 0) {
  const { plot } = useShell();
  const [s, set] = useState<{ data?: T; cachedAt?: string | null; error?: string }>({});
  useEffect(() => {
    let live = true;
    set({});
    if (plot) api<T>(`/api/v1/plots/${plot.id}${suffix}`)
      .then(r => live && set(r)).catch(e => live && set({ error: e.message }));
    return () => { live = false; };
  }, [plot, suffix, version]);
  return { ...s, plot };
}

export function Status({ s }: { s: { plot?: unknown; data?: unknown; error?: string; cachedAt?: string | null } }) {
  if (!s.plot) return <p><Link className="underline" href="/plots/new">Draw your first plot</Link> to begin.</p>;
  if (s.error) return <p role="alert" className="text-red-700">{s.error}</p>;
  if (!s.data) return <p>Loading…</p>;
  if (!s.cachedAt) return null;
  const mins = Math.round((Date.now() - Date.parse(s.cachedAt)) / 60000);
  return <p className="rounded bg-amber p-2 font-semibold text-black">Offline mode: data synced {mins < 60 ? `${mins} min` : `${Math.round(mins / 60)} h`} ago</p>;
}

export default function Shell({ children }: { children: React.ReactNode }) {
  const [plots, setPlots] = useState<Saved[]>([]);
  const [active, setActive] = useState("");
  const [lowData, setLow] = useState(false);
  useEffect(() => { (async () => {
    const p = (await load<Saved[]>("plots")) ?? [];
    setPlots(p); setActive((await load<string>("active")) ?? p[0]?.id ?? "");
    setLow((await load<boolean>("lowData")) ?? false);
  })(); }, []);
  const choose = (id: string) => { setActive(id); save("active", id); };
  const addPlot = async (p: Saved) => {
    const next = [...plots, p]; setPlots(next); await save("plots", next); choose(p.id);
  };
  const plot = plots.find(p => p.id === active);
  return <C.Provider value={{ plot, addPlot, lowData }}>
    <header className="flex flex-wrap items-center gap-2 bg-forest p-3 text-white">
      <b className="mr-auto">AgroPulse Ghana</b>
      {plots.length > 0 && <select aria-label="Plot" className="min-h-11 rounded text-black" value={active} onChange={e => choose(e.target.value)}>
        {plots.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select>}
      <label className="flex min-h-11 items-center gap-1"><input type="checkbox" checked={lowData}
        onChange={e => { setLow(e.target.checked); save("lowData", e.target.checked); }} />Low data</label>
    </header>
    <main className="mx-auto max-w-2xl space-y-3 p-3 pb-24">{children}</main>
    <nav className="fixed inset-x-0 bottom-0 z-[1000] flex justify-around border-t bg-white">
      {[["/","Weather"],["/planting","Plant"],["/irrigation","Water"],["/rotation","Rotate"],["/plots/new","Add plot"]].map(([h, t]) =>
        <Link key={h} href={h} className="grid min-h-12 flex-1 place-items-center font-semibold text-forest">{t}</Link>)}
    </nav>
  </C.Provider>;
}
