from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any

from app.domain.enums import SourceType


class Location(BaseModel):
    country: str = 'RU'
    region: str | None = None
    city: str | None = None
    district: str | None = None


class CollectionTask(BaseModel):
    source: SourceType
    category: str
    location: Location
    max_items: int = 50


class PlaceNormalized(BaseModel):
    source: SourceType
    source_place_id: str | None = None
    url: str

    name: str
    category: str

    address: str | None = None
    lat: float | None = None
    lon: float | None = None

    legal_name: str | None = None
    inn: str | None = None

    phones: list[str] = Field(default_factory=list)
    website: str | None = None

    opening_status: str | None = None
    opening_hours: list[str] = Field(default_factory=list)

    rating: float | None = None
    ratings_count: int | None = None
    reviews_count: int | None = None

    categories: list[str] = Field(default_factory=list)

    region: str | None = None
    city: str | None = None
    district: str | None = None

    raw_payload: dict[str, Any] = Field(default_factory=dict)


class CollectionResult(BaseModel):
    task: CollectionTask
    total_found: int
    items: list[PlaceNormalized] = Field(default_factory=list)