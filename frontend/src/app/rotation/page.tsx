"use client";
import { Status, useApi } from "@/components/ui/Shell";
import type { Rotation } from "@/types/agropulse";
const nice = (c?: string) => c?.replaceAll("_", " ") ?? "None logged";
export default function Page() {
  const s = useApi<Rotation>("/crop-rotation"), d = s.data;
  return <><h1 className="text-xl font-bold">Crop rotation</h1><Status s={s} />
    {d && <ol className="space-y-3 border-l-4 border-forest pl-3">
      <li className="card capitalize">Earlier crop: {nice(d.history.at(-2))}</li>
      <li className="card capitalize">Latest logged crop: {nice(d.history.at(-1))}</li>
      <li><h2 className="font-bold capitalize">Next: {d.season} season</h2>
        {d.recommendations.map(r => <div key={r.crop} className="card mt-2"><b>{r.name}</b>
          <p>{r.family} · {r.days} days</p>
          {r.reason.includes("nitrogen") && <span className="rounded bg-green-100 px-2">+ Nitrogen fixer</span>}
          <p>{r.reason}</p></div>)}</li></ol>}</>;
}
