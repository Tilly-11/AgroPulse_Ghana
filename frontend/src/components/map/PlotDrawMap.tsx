"use client";
import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet-draw";
import "leaflet/dist/leaflet.css";
import "leaflet-draw/dist/leaflet.draw.css";
import area from "@turf/area";
import { REGIONS } from "@/lib/ghanaRegions";
import { useShell } from "@/components/ui/Shell";

export default function PlotDrawMap({ onDraw }: { onDraw: (g: GeoJSON.Polygon | null) => void }) {
  const el = useRef<HTMLDivElement>(null), map = useRef<L.Map>(), tiles = useRef<L.TileLayer>();
  const [satellite, setSat] = useState(false), [m2, setM2] = useState(0);
  const { lowData } = useShell();
  useEffect(() => {
    const m = L.map(el.current!).setView([7.9, -1.0], 7);
    map.current = m;
    const drawn = new L.FeatureGroup().addTo(m);
    m.addControl(new L.Control.Draw({ draw: { polygon: { showArea: false, allowIntersection: false },
      polyline: false, rectangle: false, circle: false, marker: false, circlemarker: false },
      edit: { featureGroup: drawn } }));
    const update = () => {
      const layer = drawn.getLayers()[0] as L.Polygon | undefined;
      const g = layer ? (layer.toGeoJSON().geometry as GeoJSON.Polygon) : null;
      setM2(g ? area(g) : 0); onDraw(g);
    };
    m.on(L.Draw.Event.CREATED, e => { drawn.clearLayers(); drawn.addLayer((e as L.DrawEvents.Created).layer); update(); });
    m.on(L.Draw.Event.EDITED, update); m.on(L.Draw.Event.DELETED, update);
    return () => { m.remove(); };
  }, [onDraw]);
  useEffect(() => {
    tiles.current?.remove();
    tiles.current = (satellite && !lowData
      ? L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", { attribution: "Imagery © Esri" })
      : L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "© OpenStreetMap contributors" })
    ).addTo(map.current!);
  }, [satellite, lowData]);
  return <div className="space-y-2">
    <div className="flex flex-wrap gap-2">
      <select aria-label="Jump to region" className="min-h-11 border" defaultValue="" onChange={e => {
        const r = REGIONS[Number(e.target.value)]; map.current?.flyTo([r[1], r[2]], 12); }}>
        <option value="" disabled>Jump to region</option>{REGIONS.map((r, i) => <option key={r[0]} value={i}>{r[0]}</option>)}</select>
      <button type="button" className="btn" onClick={() => navigator.geolocation.getCurrentPosition(
        p => map.current?.flyTo([p.coords.latitude, p.coords.longitude], 17), () => alert("Location unavailable"))}>Use my location</button>
      {!lowData && <button type="button" className="btn" onClick={() => setSat(!satellite)}>{satellite ? "Street view" : "Satellite"}</button>}
    </div>
    <div ref={el} className="h-[55vh] rounded-xl" />
    <p>{(m2 / 4046.856).toFixed(2)} acres · {(m2 / 10000).toFixed(2)} ha</p>
  </div>;
}
