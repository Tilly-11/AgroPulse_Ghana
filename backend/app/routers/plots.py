import json
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from shapely.geometry import shape
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import AEZ, Plot
from ..schemas import PlotIn
from ..services.soil_service import fetch_and_store_soil, texture_class

router = APIRouter(prefix="/api/v1/plots", tags=["plots"])


def fallback_aez(lat: float, lon: float) -> str:
    """Rough estimate until AEZ polygons are loaded."""
    if lat >= 10.4:
        return "sudan_savannah"
    if lat >= 8.5:
        return "guinea_savannah"
    if lat >= 7.5:
        return "transitional"
    if lat < 5.9 and lon < -1.8:
        return "rain_forest"
    if lat < 5.35 or (lat < 6.3 and lon > -0.5):
        return "coastal_savannah"
    return "deciduous_forest"


async def load_plot(db: AsyncSession, plot_id: uuid.UUID):
    """Return (plot, aez, lat, lon)."""
    q = (select(Plot, AEZ, func.ST_Y(func.ST_Centroid(Plot.boundary)),
                func.ST_X(func.ST_Centroid(Plot.boundary)))
         .join(AEZ, Plot.aez_id == AEZ.id).where(Plot.id == plot_id))
    row = (await db.execute(q)).first()
    if not row:
        raise HTTPException(404, "Plot not found")
    return row


def view(plot: Plot, aez: AEZ) -> dict:
    soil = None
    if plot.awc_mm_per_m is not None:
        soil = dict(sand_pct=plot.soil_sand_pct, silt_pct=plot.soil_silt_pct,
                    clay_pct=plot.soil_clay_pct, taw_mm_per_m=plot.awc_mm_per_m,
                    texture=texture_class(plot.soil_sand_pct, plot.soil_silt_pct, plot.soil_clay_pct))
    return dict(id=plot.id, name=plot.name, area_hectares=plot.area_ha,
                area_acres=plot.area_ha * 2.47105, aez=aez.code, regime=aez.regime,
                irrigation_type=plot.irrigation_type, soil=soil)


@router.post("", status_code=201)
async def create_plot(body: PlotIn, tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    centre = shape(body.polygon_geojson).centroid
    plot = Plot(user_id=body.user_id, name=body.plot_name, irrigation_type=body.irrigation_type,
                boundary=func.ST_SetSRID(func.ST_GeomFromGeoJSON(
                    json.dumps(body.polygon_geojson)), 4326))
    db.add(plot)
    try:
        await db.flush()
    except IntegrityError as exc:
        raise HTTPException(400, "Unknown user or invalid plot") from exc
    await db.refresh(plot)  # picks up trigger-assigned zone and computed area
    if plot.aez_id is None:
        code = fallback_aez(centre.y, centre.x)
        plot.aez_id = await db.scalar(select(AEZ.id).where(AEZ.code == code))
    await db.commit()
    tasks.add_task(fetch_and_store_soil, plot.id, centre.y, centre.x)
    p, aez, *_ = await load_plot(db, plot.id)
    return view(p, aez)


@router.get("/{plot_id}")
async def get_plot(plot_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    plot, aez, *_ = await load_plot(db, plot_id)
    return view(plot, aez)
