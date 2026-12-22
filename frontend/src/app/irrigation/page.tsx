"use client";
import { useEffect, useState } from "react";
import { Status, useApi } from "@/components/ui/Shell";
import { api } from "@/lib/api";
import { load, save } from "@/lib/offlineDb";
import type { Crop, Schedule } from "@/types/agropulse";
export default function Page() {
  const [v, setV] = useState(0);
  const s = useApi<Schedule>("/irrigation-schedule", v);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [done, setDone] = useState<string[]>([]);
  const [msg, setMsg] = useState("");
  const key = `watered:${s.plot?.id}`;
  useEffect(() => { api<Crop[]>("/api/v1/crops").then(r => setCrops(r.data)).catch(() => {}); }, []);
  useEffect(() => { load<string[]>(key).then(x => setDone(x ?? [])); }, [key]);
  const mark = (date: string) => { const n = [...done, date]; setDone(n); save(key, n); };
  async function log(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      await api(`/api/v1/plots/${s.plot!.id}/cycles`, { crop_id: Number(f.get("crop")), sowing_date: f.get("date") });
      setMsg("Crop saved"); setV(v + 1);
    } catch (x) { setMsg((x as Error).message); }
  }
  return <><h1 className="text-xl font-bold">Watering, next 7 days</h1><Status s={s} />
    {s.plot && <form onSubmit={log} className="card flex flex-wrap gap-2">
      <select name="crop" required aria-label="Crop" className="min-h-11 border">{crops.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
      <input name="date" type="date" required aria-label="Sowing date" className="min-h-11 border" />
      <button className="btn">Log planting</button><span>{msg}</span></form>}
    {s.data?.soil_estimated && <p>Soil water capacity is estimated for this plot.</p>}
    {s.data?.schedule.map(d => <div key={d.date} className={`card border-l-8 ${d.irrigate ? "border-l-water" : ""}`}>
      <b>{d.date}: {d.irrigate ? "Irrigate" : d.reason.includes("rain") ? "Skip (rain forecast)" : "No watering needed"}</b>
      <p>Deficit {d.deficit_mm} mm</p>
      {d.irrigate && <><p>{d.apply_mm} mm = {d.litres.toLocaleString()} L ≈ {Math.ceil(d.litres / 15)} cans (15 L) or {Math.ceil(d.litres / 200)} drums (200 L)</p>
        <button className="btn" disabled={done.includes(d.date)} onClick={() => mark(d.date)}>{done.includes(d.date) ? "Watered" : "Mark as watered"}</button></>}
    </div>)}</>;
}
