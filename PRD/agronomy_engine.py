"""AgroPulse Ghana core calculations (standard library only)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Sequence


@dataclass(frozen=True)
class Crop:
    code: str
    name: str
    category: str
    family: str
    t_base_c: float
    t_cap_c: float
    days_to_maturity: int
    gdd_maturity: int
    root_depth_m: float
    kc_ini: float
    kc_mid: float
    kc_end: float
    mad_fraction: float
    drought_tolerance: str
    n_role: str
    is_reference: bool = False


def _crop(code, name, cat, fam, tb, tc, days, root, ki, km, ke, mad, drought, n, ref=False):
    # GDD estimate: duration x (typical Ghana mean of 27 C, capped, minus base)
    gdd = round(days * (min(27, tc) - tb))
    return Crop(code, name, cat, fam, tb, tc, days, gdd, root, ki, km, ke, mad, drought, n, ref)


CROPS: dict[str, Crop] = {c.code: c for c in [
    _crop("maize_obatanpa", "Maize (Obatanpa)", "cereal", "Poaceae", 10, 30, 110, 1.0, .30, 1.20, .50, .55, "medium", "heavy_feeder"),
    _crop("maize_omankwa", "Maize (Omankwa)", "cereal", "Poaceae", 10, 30, 90, 1.0, .30, 1.20, .50, .55, "medium", "heavy_feeder"),
    _crop("sorghum", "Sorghum", "cereal", "Poaceae", 10, 34, 115, 1.2, .30, 1.05, .55, .55, "high", "moderate"),
    _crop("millet", "Millet", "cereal", "Poaceae", 10, 35, 90, 1.2, .30, 1.00, .30, .55, "high", "moderate"),
    _crop("rice_lowland", "Rice (Lowland)", "cereal", "Poaceae", 10, 35, 120, .6, 1.05, 1.20, .90, .20, "low", "heavy_feeder"),
    _crop("rice_upland", "Rice (Upland)", "cereal", "Poaceae", 10, 35, 110, .7, 1.00, 1.15, .70, .20, "low", "heavy_feeder"),
    _crop("cowpea", "Cowpea", "legume", "Fabaceae", 10, 35, 65, .8, .40, 1.05, .35, .45, "high", "fixer"),
    _crop("groundnut", "Groundnut", "legume", "Fabaceae", 10, 33, 110, .7, .40, 1.15, .60, .50, "medium", "fixer"),
    _crop("soybean", "Soybean", "legume", "Fabaceae", 10, 33, 110, .9, .40, 1.15, .50, .50, "medium", "fixer"),
    _crop("cassava", "Cassava", "root_tuber", "Euphorbiaceae", 13, 35, 330, 1.0, .30, 1.10, .50, .60, "high", "moderate"),
    _crop("yam", "Yam", "root_tuber", "Dioscoreaceae", 12, 34, 270, 1.0, .50, 1.10, .95, .40, "medium", "heavy_feeder"),
    _crop("sweet_potato", "Sweet Potato", "root_tuber", "Convolvulaceae", 12, 34, 110, 1.0, .50, 1.15, .65, .65, "medium", "moderate"),
    _crop("tomato", "Tomato", "vegetable", "Solanaceae", 10, 30, 110, .8, .60, 1.15, .80, .40, "low", "heavy_feeder"),
    _crop("okra", "Okra", "vegetable", "Malvaceae", 12, 35, 65, .6, .50, 1.05, .90, .45, "high", "moderate"),
    _crop("chili_legon18", "Chili Pepper (Legon 18)", "vegetable", "Solanaceae", 12, 32, 120, .7, .60, 1.05, .90, .30, "medium", "moderate"),
    _crop("garden_egg", "Garden Eggs", "vegetable", "Solanaceae", 12, 33, 130, .8, .60, 1.05, .90, .45, "medium", "moderate"),
    _crop("onion", "Onion", "vegetable", "Amaryllidaceae", 7, 30, 120, .4, .70, 1.05, .75, .30, "low", "moderate"),
    _crop("cocoa", "Cocoa", "tree", "Malvaceae", 18, 32, 1825, 1.5, 1.00, 1.05, 1.05, .30, "low", "moderate", True),
    _crop("plantain", "Plantain", "tree", "Musaceae", 14, 34, 365, .7, .50, 1.10, 1.00, .35, "low", "heavy_feeder", True),
]}

# ---------- Agro-ecological zones ----------
REGION_AEZ = {
    "greater accra": "coastal_savannah", "eastern": "deciduous_forest",
    "ashanti": "deciduous_forest", "bono": "deciduous_forest",
    "ahafo": "deciduous_forest", "western north": "deciduous_forest",
    "western": "rain_forest", "bono east": "transitional", "oti": "transitional",
    "northern": "guinea_savannah", "savannah": "guinea_savannah",
    "north east": "guinea_savannah", "upper east": "sudan_savannah",
    "upper west": "sudan_savannah",  # per PRD; much of it is agronomically Guinea savannah
}
UNIMODAL = {"guinea_savannah", "sudan_savannah"}


def classify_aez(region: str, lat: float) -> str:
    """Fallback when no PostGIS AEZ polygon matches."""
    r = region.strip().lower().removesuffix(" region")
    if r == "central":
        return "coastal_savannah" if lat < 5.35 else "deciduous_forest"
    if r == "volta":
        return "coastal_savannah" if lat < 6.3 else "deciduous_forest"
    if r not in REGION_AEZ:
        raise ValueError(f"Unknown region: {region}")
    return REGION_AEZ[r]


def season_for(aez: str, day: date) -> str:
    m = day.month
    if aez in UNIMODAL:
        return "single" if 5 <= m <= 10 else "dry"
    if 3 <= m <= 7:
        return "major"
    return "minor" if 9 <= m <= 11 else "dry"  # August break counts as dry


# ---------- ET0 (FAO-56 Penman-Monteith) ----------
def _svp(t: float) -> float:
    return 0.6108 * math.exp(17.27 * t / (t + 237.3))


def et0_penman_monteith(t_min: float, t_max: float, rh_mean: float, wind_2m: float,
                        solar_mj: float, lat_deg: float, day: date,
                        elevation_m: float = 100.0) -> float:
    """Daily reference ET in mm. wind in m/s, solar in MJ/m2/day, G = 0."""
    if t_max < t_min or not 0 <= rh_mean <= 100 or wind_2m < 0 or solar_mj < 0:
        raise ValueError("Invalid weather input")
    t = (t_min + t_max) / 2
    es = (_svp(t_min) + _svp(t_max)) / 2
    ea = es * rh_mean / 100
    delta = 4098 * _svp(t) / (t + 237.3) ** 2
    pressure = 101.3 * ((293 - 0.0065 * elevation_m) / 293) ** 5.26
    gamma = 0.000665 * pressure

    j = day.timetuple().tm_yday
    phi = math.radians(lat_deg)
    dr = 1 + 0.033 * math.cos(2 * math.pi * j / 365)
    dec = 0.409 * math.sin(2 * math.pi * j / 365 - 1.39)
    ws = math.acos(-math.tan(phi) * math.tan(dec))
    ra = (24 * 60 / math.pi) * 0.0820 * dr * (
        ws * math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.sin(ws))
    rso = (0.75 + 2e-5 * elevation_m) * ra
    cloud = 1.35 * min(solar_mj / rso, 1.0) - 0.35
    rnl = (4.903e-9 * ((t_max + 273.16) ** 4 + (t_min + 273.16) ** 4) / 2
           * (0.34 - 0.14 * math.sqrt(ea)) * cloud)
    rn = 0.77 * solar_mj - rnl
    num = 0.408 * delta * rn + gamma * (900 / (t + 273)) * wind_2m * (es - ea)
    return max(0.0, num / (delta + gamma * (1 + 0.34 * wind_2m)))


def harmattan_factor(day: date, aez: str, weather_measured: bool) -> float:
    """Measured humidity and wind already capture Harmattan inside ET0, so the
    uplift applies only to estimated inputs, to avoid double counting."""
    if weather_measured or day.month not in (11, 12, 1, 2):
        return 1.0
    return {"sudan_savannah": 1.15, "guinea_savannah": 1.12,
            "coastal_savannah": 1.05}.get(aez, 1.0)


# ---------- Growing degree days ----------
def daily_gdd(crop: Crop, t_min: float, t_max: float) -> float:
    clip = lambda t: min(max(t, crop.t_base_c), crop.t_cap_c)
    return (clip(t_min) + clip(t_max)) / 2 - crop.t_base_c


def gdd_progress(crop: Crop, temps: Sequence[tuple[float, float]]) -> tuple[float, float]:
    total = sum(daily_gdd(crop, lo, hi) for lo, hi in temps)
    return total, min(1.0, total / crop.gdd_maturity)


# ---------- Irrigation ----------
def crop_kc(crop: Crop, progress: float) -> float:
    """Simplified FAO-56 curve on fraction of GDD completed."""
    if progress < 0.2:
        return crop.kc_ini
    if progress < 0.45:
        return crop.kc_ini + (crop.kc_mid - crop.kc_ini) * (progress - 0.2) / 0.25
    if progress < 0.75:
        return crop.kc_mid
    return crop.kc_mid + (crop.kc_end - crop.kc_mid) * min(1, (progress - 0.75) / 0.25)


@dataclass(frozen=True)
class IrrigationAdvice:
    depletion_mm: float
    irrigate_now: bool
    depth_mm: float
    litres: float
    reason: str


def irrigation_step(crop: Crop, progress: float, prev_depletion_mm: float, et0_mm: float,
                    rain_mm: float, irrigation_mm: float, awc_mm_per_m: float,
                    area_m2: float, forecast_48h: Sequence[tuple[float, float]],
                    harmattan: float = 1.0) -> IrrigationAdvice:
    """forecast_48h holds (rain_mm, probability_pct) for each of the next 2 days.
    Depletion 0 means field capacity."""
    effective_rain = 0.0 if rain_mm < 2 else 0.8 * rain_mm
    etc = et0_mm * crop_kc(crop, progress) * harmattan
    taw = awc_mm_per_m * crop.root_depth_m
    depletion = min(taw, max(0.0, prev_depletion_mm + etc - effective_rain - irrigation_mm))
    due = depletion >= crop.mad_fraction * taw
    # "Likely" rain: sum of days with >60% probability reaches 5 mm
    rain_coming = sum(mm for mm, p in forecast_48h if p > 60) >= 5
    irrigate = due and not rain_coming
    depth = depletion if irrigate else 0.0
    reason = ("Irrigate now" if irrigate else
              "Hold: rain likely within 48 h" if due else "Soil moisture adequate")
    return IrrigationAdvice(round(depletion, 1), irrigate, round(depth, 1),
                            round(depth * area_m2), reason)  # 1 mm on 1 m2 = 1 L


# ---------- Planting advisor ----------
def planting_status(crop: Crop, aez: str, day: date, past_rain_mm: Sequence[float],
                    forecast_rain_mm: Sequence[float],
                    can_irrigate: bool = False) -> tuple[str, str]:
    """past_rain_mm: oldest first; forecast_rain_mm: next 14 days."""
    if len(past_rain_mm) < 5 or len(forecast_rain_mm) < 14:
        raise ValueError("Need 5 past days and 14 forecast days")
    if season_for(aez, day) == "dry":
        if can_irrigate:
            return "Irrigation Required to Sow", "Outside the rainy season"
        return "Wait (False Start Risk)", "Outside the rainy season"
    onset = sum(past_rain_mm[-5:]) >= 20
    dry_run = longest = 0
    for mm in forecast_rain_mm[:14]:
        dry_run = dry_run + 1 if mm < 1 else 0
        longest = max(longest, dry_run)
    limit = {"high": 10, "medium": 7, "low": 5}[crop.drought_tolerance]
    if onset and longest < limit:
        return "Safe to Sow", "Onset confirmed and no damaging dry spell forecast"
    if can_irrigate:
        return "Irrigation Required to Sow", "Rain alone is not yet reliable"
    why = f"{longest}-day dry spell forecast" if onset else "Under 20 mm in the last 5 days"
    return "Wait (False Start Risk)", why


# ---------- Rotation ----------
def recommend_rotation(history: Sequence[str], aez: str, season: str,
                       top_n: int = 3) -> list[tuple[str, str]]:
    """history: crop codes, oldest first. season: major, minor or single."""
    if season == "dry":
        raise ValueError("Rotation advice covers rainy seasons only")
    last = CROPS[history[-1]] if history else None
    recent_families = {CROPS[c].family for c in history[-2:]}
    results = []
    for c in CROPS.values():
        if c.is_reference or (last and c.family == last.family):
            continue
        if c.family == "Solanaceae" and "Solanaceae" in recent_families:
            continue
        if season == "minor" and c.days_to_maturity > 100:
            continue
        score, why = 0, []
        if last and last.n_role == "heavy_feeder" and c.n_role == "fixer":
            score += 5
            why.append(f"restores nitrogen after {last.name}")
        if season == "minor" and c.drought_tolerance == "high":
            score += 3
            why.append("short and drought-tolerant for the minor season")
        if season == "major" and c.days_to_maturity >= 110:
            score += 2
            why.append("uses the long major season")
        if season == "single" and c.days_to_maturity > 180:
            continue
        results.append((score, c.code, "; ".join(why) or "different family from last crop"))
    results.sort(key=lambda r: -r[0])
    return [(code, why) for _, code, why in results[:top_n]]
