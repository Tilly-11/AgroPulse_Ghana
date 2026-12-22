"use client";
import dynamic from "next/dynamic";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useShell } from "@/components/ui/Shell";
import { api } from "@/lib/api";
import type { Plot } from "@/types/agropulse";
const Map = dynamic(() => import("@/components/map/PlotDrawMap"), { ssr: false });
export default function Page() {
  const [geo, setGeo] = useState<GeoJSON.Polygon | null>(null);
  const [name, setName] = useState(""), [water, setWater] = useState("rainfed"), [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const { addPlot } = useShell(), router = useRouter();
  async function submit() {
    setBusy(true);
    try {
      const { data } = await api<Plot>("/api/v1/plots", { user_id: process.env.NEXT_PUBLIC_USER_ID,
        plot_name: name, polygon_geojson: geo, irrigation_type: water });
      await addPlot({ id: data.id, name: data.name }); router.push("/");
    } catch (e) { setMsg((e as Error).message); setBusy(false); }
  }
  return <><h1 className="text-xl font-bold">Add a plot</h1><Map onDraw={setGeo} />
    <input className="min-h-11 w-full border px-2" placeholder="Plot name" value={name} onChange={e => setName(e.target.value)} />
    <select aria-label="Irrigation type" className="min-h-11 w-full border" value={water} onChange={e => setWater(e.target.value)}>
      {["rainfed","drip","sprinkler","manual_watering_can"].map(x => <option key={x} value={x}>{x.replaceAll("_", " ")}</option>)}</select>
    <button className="btn w-full" disabled={!geo || !name || busy} onClick={submit}>Save plot</button><p role="alert">{msg}</p></>;
}
