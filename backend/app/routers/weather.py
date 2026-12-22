import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..services.weather_service import get_weather
from .plots import load_plot

router = APIRouter(prefix="/api/v1/plots", tags=["weather"])


@router.get("/{plot_id}/weather")
async def weather(plot_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    _, _, lat, lon = await load_plot(db, plot_id)
    data = await get_weather(db, plot_id, lat, lon)
    today = date.today()
    past = [d for d in data["days"] if d["log_date"] < today][-7:]
    ahead = [d for d in data["days"] if d["log_date"] >= today][:7]
    alerts, current, h = [], None, data["hourly"]
    for d in ahead:
        if (d["t_max_c"] or 0) > 36:
            alerts.append({"type": "heat_stress", "date": d["log_date"]})
        if (d["rain_mm"] or 0) > 40:
            alerts.append({"type": "flood_runoff", "date": d["log_date"]})
    if h:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:00")
        i = h["time"].index(now)
        current = {k: v[i] for k, v in h.items()}
        six = list(zip(h["wind_speed_10m"][i:i+6], h["precipitation_probability"][i:i+6]))
        if len(six) == 6 and all(w is not None and p is not None and w * 3.6 < 15 and p < 20
                                 for w, p in six):
            alerts.append({"type": "spray_window", "from": now, "hours": 6})
        winds = [d["wind_2m_ms"] for d in past if d["wind_2m_ms"] is not None]
        t = ahead[0] if ahead else None
        if (today.month in (11, 12, 1, 2) and t and winds and t["rh_mean_pct"] is not None
                and t["rh_mean_pct"] < 30 and t["wind_2m_ms"] > sum(winds) / len(winds)):
            alerts.append({"type": "harmattan_desiccation",
                           "advice": "Mulch and irrigate more often"})
    return dict(source=data["source"], current=current,
                past_7_day_rain_mm=round(sum(d["rain_mm"] or 0 for d in past), 1),
                forecast=ahead, alerts=alerts)
