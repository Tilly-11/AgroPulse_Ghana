import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import agronomy_engine as ag
from ..database import get_db
from ..models import Crop, Cycle
from ..schemas import CycleIn
from ..services.weather_service import get_weather
from .plots import load_plot

router = APIRouter(prefix="/api/v1/plots", tags=["advisory"])


async def forecast(db, plot_id, lat, lon):
    data = await get_weather(db, plot_id, lat, lon)
    if data["source"] != "open_meteo":
        raise HTTPException(503, "Forecast unavailable; try again later")
    return data["days"]


@router.get("/{plot_id}/planting-advisor")
async def planting(plot_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    plot, aez, lat, lon = await load_plot(db, plot_id)
    days, today = await forecast(db, plot_id, lat, lon), date.today()
    past = [d["rain_mm"] or 0 for d in days if d["log_date"] < today]
    ahead = [d["rain_mm"] or 0 for d in days if d["log_date"] >= today]
    out = {"safe_to_sow": [], "wait_false_start_risk": [], "irrigation_required": []}
    keys = {"Safe to Sow": "safe_to_sow", "Wait (False Start Risk)": "wait_false_start_risk",
            "Irrigation Required to Sow": "irrigation_required"}
    for crop in ag.CROPS.values():
        if not crop.is_reference:
            status, why = ag.planting_status(crop, aez.code, today, past, ahead,
                                             plot.irrigation_type != "rainfed")
            out[keys[status]].append({"crop": crop.code, "name": crop.name, "reason": why})
    return out


@router.post("/{plot_id}/cycles", status_code=201)
async def add_cycle(plot_id: uuid.UUID, body: CycleIn, db: AsyncSession = Depends(get_db)):
    _, aez, *_ = await load_plot(db, plot_id)
    if not await db.get(Crop, body.crop_id):
        raise HTTPException(404, "Crop not found")
    cycle = Cycle(plot_id=plot_id, crop_id=body.crop_id, sown_on=body.sowing_date,
                  season=ag.season_for(aez.code, body.sowing_date),
                  season_year=body.sowing_date.year,
                  status="planned" if body.sowing_date > date.today() else "active")
    db.add(cycle)
    await db.commit()
    return {"id": cycle.id, "season": cycle.season, "status": cycle.status}


@router.get("/{plot_id}/irrigation-schedule")
async def schedule(plot_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    plot, aez, lat, lon = await load_plot(db, plot_id)
    today = date.today()
    row = (await db.execute(
        select(Cycle, Crop.code).join(Crop, Cycle.crop_id == Crop.id)
        .where(Cycle.plot_id == plot_id, Cycle.status.in_(["active", "planned"]),
               Cycle.sown_on <= today)
        .order_by(Cycle.sown_on.desc()).limit(1))).first()
    if not row:
        raise HTTPException(404, "No sown crop on this plot")
    cycle, code = row
    crop = ag.CROPS[code]
    days = [d for d in await forecast(db, plot_id, lat, lon)
            if cycle.sown_on <= d["log_date"] < today + timedelta(days=7)]
    temps = [(d["t_min_c"], d["t_max_c"]) for d in days if d["t_min_c"] is not None]
    avg_gdd = ag.gdd_progress(crop, temps)[0] / max(1, len(temps))
    awc = plot.awc_mm_per_m or 120
    area = plot.area_ha * 10_000
    depletion, out = 0.0, []
    for i, d in enumerate(days):
        progress = min(1, ((d["log_date"] - cycle.sown_on).days + 1) * avg_gdd / crop.gdd_maturity)
        nxt = [(x["rain_mm"] or 0, x["rain_prob_pct"] or 0) for x in days[i+1:i+3]]
        rain = d["rain_mm"] or 0
        if d["log_date"] >= today and (d["rain_prob_pct"] or 0) <= 60:
            rain = 0  # do not count on unlikely rain
        if d["et0_mm"] is None:
            raise HTTPException(503, "Incomplete weather data")
        a = ag.irrigation_step(crop, progress, depletion, d["et0_mm"], rain, 0, awc, area, nxt,
                               ag.harmattan_factor(d["log_date"], aez.code, True))
        depletion = 0.0 if a.irrigate_now else a.depletion_mm  # assumes advice was followed
        if d["log_date"] >= today:
            out.append({"date": d["log_date"], "deficit_mm": a.depletion_mm,
                        "irrigate": a.irrigate_now, "apply_mm": a.depth_mm,
                        "litres": a.litres, "reason": a.reason})
    return dict(crop=crop.code, soil_estimated=plot.awc_mm_per_m is None, schedule=out)


@router.get("/{plot_id}/crop-rotation")
async def rotation(plot_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    _, aez, *_ = await load_plot(db, plot_id)
    history = list(await db.scalars(
        select(Crop.code).join(Cycle, Cycle.crop_id == Crop.id)
        .where(Cycle.plot_id == plot_id, Cycle.status != "failed")
        .order_by(Cycle.sown_on)))
    month = date.today().month
    if aez.regime == "unimodal":
        season = "single"
    else:
        season = "minor" if 3 <= month <= 8 else "major"  # next season to plan for
    recs = ag.recommend_rotation(history, aez.code, season)
    return dict(season=season, history=history, recommendations=[
        dict(crop=c, name=ag.CROPS[c].name, family=ag.CROPS[c].family,
             days=ag.CROPS[c].days_to_maturity, reason=why) for c, why in recs])
