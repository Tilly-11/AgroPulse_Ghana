"use client";
import { useState } from "react";
import { Status, useApi } from "@/components/ui/Shell";
import type { Planting } from "@/types/agropulse";
const TABS = [["safe_to_sow","Safe to sow","bg-green-700"],["wait_false_start_risk","Wait","bg-amber"],["irrigation_required","Irrigate to sow","bg-water"]] as const;
export default function Page() {
  const s = useApi<Planting>("/planting-advisor");
  const [tab, setTab] = useState(0);
  const d = s.data, [key, , colour] = TABS[tab];
  return <><h1 className="text-xl font-bold">Planting advisor</h1><Status s={s} />
    {d && <>
      <label className="card block">Rain in last 5 days: {d.rain_5d_mm} mm of 20 mm
        <progress className="w-full" max={20} value={d.rain_5d_mm} /></label>
      <div className="flex gap-1">{TABS.map(([k, t, c], i) => <button key={k} onClick={() => setTab(i)}
        className={`min-h-11 flex-1 rounded-lg border ${i === tab ? `${c} text-white` : "bg-white"}`}>{t} ({d[k].length})</button>)}</div>
      {d[key].map(c => <div key={c.crop} className="card"><span className={`mr-2 inline-block h-3 w-3 rounded-full ${colour}`} /><b>{c.name}</b><p>{c.reason}</p></div>)}
    </>}</>;
}
