import time
from datetime import date, timedelta

import httpx
from sqlalchemy.dialects.postgresql import insert
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from agronomy_engine import et0_penman_monteith
from ..config import settings
from ..models import WeatherLog

U10_TO_U2 = 0.748  # 4.87 / ln(67.8*10 - 5.42)
_cache: dict = {}  # per process


def _transient(e: BaseException) -> bool:
    return isinstance(e, httpx.TransportError) or (
        isinstance(e, httpx.HTTPStatusError) and e.response.status_code >= 500)


@retry(retry=retry_if_exception(_transient), stop=stop_after_attempt(3),
       wait=wait_exponential(max=8), reraise=True)
async def get_json(client: httpx.AsyncClient, url: str, params) -> dict:
    r = await client.get(url, params=params)
    r.raise_for_status()
    return r.json()


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _row(d: date, lat, tmin, tmax, rh, u2, solar, rain, prob, et0=None) -> dict:
    if et0 is None and None not in (tmin, tmax, rh, u2, solar):
        et0 = et0_penman_monteith(tmin, tmax, rh, u2, solar, lat, d)
    return dict(log_date=d, t_min_c=tmin, t_max_c=tmax, rh_mean_pct=rh, wind_2m_ms=u2,
                solar_mj_m2=solar, rain_mm=rain, rain_prob_pct=prob, et0_mm=et0)


async def _open_meteo(client, lat, lon) -> dict:
    j = await get_json(client, "https://api.open-meteo.com/v1/forecast", dict(
        latitude=lat, longitude=lon, past_days=7, forecast_days=14,
        timezone="Africa/Accra", wind_speed_unit="ms",
        daily="temperature_2m_max,temperature_2m_min,precipitation_sum,"
              "precipitation_probability_max,shortwave_radiation_sum,"
              "et0_fao_evapotranspiration",
        hourly="temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation_probability"))
    d, h = j["daily"], j["hourly"]
    days = []
    for i, iso in enumerate(d["time"]):
        span = slice(i * 24, i * 24 + 24)
        wind = _mean(h["wind_speed_10m"][span])
        days.append(_row(
            date.fromisoformat(iso), lat, d["temperature_2m_min"][i], d["temperature_2m_max"][i],
            _mean(h["relative_humidity_2m"][span]), None if wind is None else wind * U10_TO_U2,
            d["shortwave_radiation_sum"][i], d["precipitation_sum"][i],
            d["precipitation_probability_max"][i]))
        if days[-1]["et0_mm"] is None:
            days[-1]["et0_mm"] = d["et0_fao_evapotranspiration"][i]
    return {"source": "open_meteo", "days": days, "hourly": h}


async def _nasa(client, lat, lon) -> dict:
    """Recent history only: NASA POWER has no forecast and lags by several days."""
    end = date.today()
    j = await get_json(client, "https://power.larc.nasa.gov/api/temporal/daily/point", dict(
        latitude=lat, longitude=lon, community="AG", format="JSON",
        start=f"{end - timedelta(days=14):%Y%m%d}", end=f"{end:%Y%m%d}",
        parameters="T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M,WS2M,ALLSKY_SFC_SW_DWN"))
    p = j["properties"]["parameter"]
    days = []
    for k in sorted(p["T2M_MAX"]):
        v = {n: (None if s[k] == -999 else s[k]) for n, s in p.items()}
        if v["T2M_MAX"] is None:
            continue
        days.append(_row(date(int(k[:4]), int(k[4:6]), int(k[6:])), lat, v["T2M_MIN"],
                         v["T2M_MAX"], v["RH2M"], v["WS2M"], v["ALLSKY_SFC_SW_DWN"],
                         v["PRECTOTCORR"], None))
    return {"source": "nasa_power", "days": days, "hourly": None}


async def get_weather(db, plot_id, lat: float, lon: float) -> dict:
    hit = _cache.get(plot_id)
    if hit and time.monotonic() - hit[0] < settings.weather_ttl:
        return hit[1]
    async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
        try:
            data = await _open_meteo(client, lat, lon)
        except httpx.HTTPError as exc:
            if not _transient(exc):
                raise
            data = await _nasa(client, lat, lon)
    today = date.today()  # Ghana is UTC+0
    rows = [dict(r, plot_id=plot_id, source=data["source"], is_forecast=r["log_date"] >= today)
            for r in data["days"]]
    if rows:
        stmt = insert(WeatherLog).values(rows)
        keys = ["plot_id", "log_date", "source", "is_forecast"]
        await db.execute(stmt.on_conflict_do_update(
            index_elements=keys,
            set_={c: stmt.excluded[c] for c in rows[0] if c not in keys}))
        await db.commit()
    if data["source"] == "open_meteo":
        _cache[plot_id] = (time.monotonic(), data)
    return data
