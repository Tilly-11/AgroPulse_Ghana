import uuid
from datetime import date

from geoalchemy2 import Geometry
from sqlalchemy import Computed, ForeignKey, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column as col


class Base(DeclarativeBase):
    pass


def uuid_pk():
    return col(primary_key=True, server_default=text("gen_random_uuid()"))


class AEZ(Base):
    __tablename__ = "agro_ecological_zones"
    id: Mapped[int] = col(primary_key=True)
    code: Mapped[str]
    regime: Mapped[str]


class Crop(Base):
    __tablename__ = "crops"
    id: Mapped[int] = col(primary_key=True)
    code: Mapped[str]


class Plot(Base):
    __tablename__ = "farm_plots"
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID]
    name: Mapped[str]
    boundary = col(Geometry("POLYGON", srid=4326, spatial_index=False))
    area_ha: Mapped[float] = col(Computed("ST_Area(boundary::geography)/10000.0"))
    aez_id: Mapped[int | None] = col(ForeignKey("agro_ecological_zones.id"))
    irrigation_type: Mapped[str]
    soil_sand_pct: Mapped[float | None]
    soil_silt_pct: Mapped[float | None]
    soil_clay_pct: Mapped[float | None]
    soil_organic_carbon_gkg: Mapped[float | None]
    awc_mm_per_m: Mapped[float | None]


class Cycle(Base):
    __tablename__ = "planting_cycles"
    id: Mapped[uuid.UUID] = uuid_pk()
    plot_id: Mapped[uuid.UUID] = col(ForeignKey("farm_plots.id"))
    crop_id: Mapped[int] = col(ForeignKey("crops.id"))
    season: Mapped[str]
    season_year: Mapped[int]
    sown_on: Mapped[date | None]
    status: Mapped[str]


class WeatherLog(Base):
    __tablename__ = "daily_weather_logs"
    plot_id: Mapped[uuid.UUID] = col(primary_key=True)
    log_date: Mapped[date] = col(primary_key=True)
    source: Mapped[str] = col(primary_key=True)
    is_forecast: Mapped[bool] = col(primary_key=True)
    t_min_c: Mapped[float | None]
    t_max_c: Mapped[float | None]
    rh_mean_pct: Mapped[float | None]
    wind_2m_ms: Mapped[float | None]
    solar_mj_m2: Mapped[float | None]
    rain_mm: Mapped[float | None]
    rain_prob_pct: Mapped[float | None]
    et0_mm: Mapped[float | None]
