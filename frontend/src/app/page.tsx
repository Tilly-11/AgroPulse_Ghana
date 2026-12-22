"use client";
import { Status, useApi } from "@/components/ui/Shell";
import type { Plot, Schedule, Weather } from "@/types/agropulse";

const ALERTS: Record<string, [string, string]> = {
  spray_window: ["bg-green-100 border-green-700", "Good time to spray or fertilise (next 6 hours)"],
  harmattan_desiccation: ["bg-orange-100 border-amber", "Harmattan drying: mulch and split watering"],
  heat_stress: ["bg-orange-100 border-amber", "Heat stress risk"],
  flood_runoff: ["bg-red-100 border-red-700", "Heavy rain and runoff risk"] };

export default function Home() {
  const info = useApi<Plot>(""), w = useApi<Weather>("/weather"), s = useApi<Schedule>("/irrigation-schedule");
  const p = info.data, now = w.data?.current, today = s.data?.schedule[0];
  return <>
    <Status s={w} />
    {p && <section className="card"><h1 className="text-xl font-bold">{p.name}</h1>
      <p>{p.area_acres.toFixed(2)} acres ({p.area_hectares.toFixed(2)} ha)</p>
      <p className="capitalize">{p.aez.replaceAll("_", " ")} · {p.regime}</p>
      <p>{p.soil ? `${p.soil.texture} · TAW ${p.soil.taw_mm_per_m} mm/m` : "Soil profile not available yet"}</p></section>}
    {now && <p className="card text-lg">Now {now.temperature_2m}°C · humidity {now.relative_humidity_2m}% · wind {(now.wind_speed_10m * 3.6).toFixed(0)} km/h</p>}
    {w.data?.alerts.map((a, i) => <p key={i} className={`rounded-lg border-l-8 p-3 ${ALERTS[a.type]?.[0]}`}>{ALERTS[a.type]?.[1] ?? a.type} {a.date}</p>)}
    {today && <p className="card border-water">Today: {today.irrigate ? `irrigate ${today.apply_mm} mm (${today.litres.toLocaleString()} L)` : today.reason}</p>}
    {w.data && <div className="flex gap-2 overflow-x-auto">{w.data.forecast.map(d =>
      <div key={d.log_date} className="card min-w-28 text-center">
        <b>{new Date(d.log_date).toLocaleDateString("en-GH", { weekday: "short" })}</b>
        <p>{d.t_max_c?.toFixed(0)}° / {d.t_min_c?.toFixed(0)}°</p>
        <p className="text-water">{d.rain_mm?.toFixed(1)} mm · {d.rain_prob_pct ?? "–"}%</p>
        <p className="text-sm">ET₀ {d.et0_mm?.toFixed(1)}</p></div>)}</div>}
  </>;
}
