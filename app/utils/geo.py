from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, urlparse


LL_PATTERN = re.compile(r'll=([0-9.\-]+),([0-9.\-]+)')
DOUBLE_ESCAPED_LL_PATTERN = re.compile(r'll=([0-9.\-]+)%2C([0-9.\-]+)', re.IGNORECASE)


def parse_ll_from_text(value: str) -> tuple[float | None, float | None]:
    if not value:
        return None, None

    candidates = [
        value,
        unquote(value),
        unquote(unquote(value)),
    ]

    for candidate in candidates:
        match = LL_PATTERN.search(candidate)
        if match:
            lon = float(match.group(1))
            lat = float(match.group(2))
            return lat, lon

        match = DOUBLE_ESCAPED_LL_PATTERN.search(candidate)
        if match:
            lon = float(match.group(1))
            lat = float(match.group(2))
            return lat, lon

    return None, None


def extract_coordinates_from_href(href: str) -> tuple[float | None, float | None]:
    if not href:
        return None, None

    lat, lon = parse_ll_from_text(href)
    if lat is not None and lon is not None:
        return lat, lon

    parsed = urlparse(href)
    query = parse_qs(parsed.query)

    for key in ('retpath', 'url', 'target'):
        values = query.get(key)
        if not values:
            continue

        for value in values:
            lat, lon = parse_ll_from_text(value)
            if lat is not None and lon is not None:
                return lat, lon

    return None, None


def extract_coordinates_from_html(html: str) -> tuple[float | None, float | None]:
    if not html:
        return None, None

    return parse_ll_from_text(html)