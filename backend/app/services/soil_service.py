import logging

import httpx

from ..config import settings
from ..database import Session
from ..models import Plot
from .weather_service import get_json

DEPTHS = {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15}


def texture_class(sand: float, silt: float, clay: float) -> str:
    """Simplified USDA texture triangle."""
    if clay >= 40:
        return "Clay"
    if clay >= 27:
        return "Sandy Clay Loam" if sand > 45 else "Clay Loam"
    if silt >= 50:
        return "Silt Loam"
    if sand >= 85:
        return "Sand"
    if sand >= 70:
        return "Loamy Sand"
    return "Sandy Loam" if sand >= 50 else "Loam"


def saxton_rawls(sand_pct: float, clay_pct: float, soc_gkg: float):
    """Return field capacity, wilting point (volume fractions) and TAW in mm/m."""
    s, c, om = sand_pct / 100, clay_pct / 100, min(soc_gkg * 0.1724, 8)
    a = -0.024*s + 0.487*c + 0.006*om + 0.005*s*om - 0.013*c*om + 0.068*s*c + 0.031
    pwp = a + 0.14*a - 0.02
    b = -0.251*s + 0.195*c + 0.011*om + 0.006*s*om - 0.027*c*om + 0.452*s*c + 0.299
    fc = b + 1.283*b*b - 0.374*b - 0.015
    return fc, pwp, (fc - pwp) * 1000


async def fetch_and_store_soil(plot_id, lat: float, lon: float) -> None:
    params = [("lat", lat), ("lon", lon), ("value", "mean")]
    params += [("property", p) for p in ("sand", "silt", "clay", "soc")]
    params += [("depth", d) for d in DEPTHS]
    try:
        async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
            j = await get_json(client, "https://rest.isric.org/soilgrids/v2.0/properties/query", params)
        out = {}
        for layer in j["properties"]["layers"]:
            vals = [(x["values"]["mean"], DEPTHS[x["label"]]) for x in layer["depths"]
                    if x["values"]["mean"] is not None]
            if vals:
                mean = sum(v * w for v, w in vals) / sum(w for _, w in vals)
                out[layer["name"]] = mean / layer["unit_measure"]["d_factor"]
        # d_factor yields sand/silt/clay in % and soc in g/kg
        sand, silt, clay, soc = (out[k] for k in ("sand", "silt", "clay", "soc"))
        async with Session() as db:
            plot = await db.get(Plot, plot_id)
            if plot:
                plot.soil_sand_pct, plot.soil_silt_pct, plot.soil_clay_pct = sand, silt, clay
                plot.soil_organic_carbon_gkg = soc
                plot.awc_mm_per_m = round(saxton_rawls(sand, clay, soc)[2], 1)
                await db.commit()
    except (httpx.HTTPError, KeyError, ValueError):
        logging.exception("Soil fetch failed for plot %s", plot_id)
