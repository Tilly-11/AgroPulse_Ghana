import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator
from shapely.geometry import shape


class PlotIn(BaseModel):
    user_id: uuid.UUID
    plot_name: str = Field(min_length=1, max_length=120)
    polygon_geojson: dict
    irrigation_type: Literal["rainfed", "drip", "sprinkler", "manual_watering_can"] = "rainfed"

    @field_validator("polygon_geojson")
    @classmethod
    def in_ghana(cls, v: dict) -> dict:
        try:
            g = shape(v)
            ok = g.geom_type == "Polygon" and g.is_valid and not g.is_empty
        except Exception as exc:
            raise ValueError("Invalid GeoJSON") from exc
        if not ok:
            raise ValueError("A valid Polygon is required")
        west, south, east, north = g.bounds
        if west < -3.3 or east > 1.3 or south < 4.5 or north > 11.2:
            raise ValueError("Polygon is outside Ghana (coordinates are [lon, lat])")
        return v


class CycleIn(BaseModel):
    crop_id: int
    sowing_date: date
