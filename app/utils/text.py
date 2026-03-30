from __future__ import annotations

from app.domain.models import Location


def build_search_query(category: str, location: Location) -> str:
    parts: list[str] = [category]

    if location.city:
        parts.append(location.city)

    if location.region and location.region not in parts:
        parts.append(location.region)

    if location.district:
        parts.append(location.district)

    return ' '.join(parts)