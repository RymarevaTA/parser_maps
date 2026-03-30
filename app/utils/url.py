from __future__ import annotations

import re


YANDEX_ORG_PATTERN = re.compile(
    r'^(https?://[^/]+/maps/org/[^/]+/\d+/?)'
)

TWOGIS_FIRM_PATTERN = re.compile(
    r'^(https?://[^/]+/[^?]*?/firm/\d+)'
)

def normalize_yandex_org_url(url: str) -> str | None:
    match = YANDEX_ORG_PATTERN.match(url)
    if not match:
        return None

    normalized = match.group(1)

    if not normalized.endswith('/'):
        normalized += '/'

    return normalized

def normalize_twogis_firm_url(url: str) -> str | None:
    match = TWOGIS_FIRM_PATTERN.match(url)
    if not match:
        return None

    normalized = match.group(1)

    if '?' in normalized:
        normalized = normalized.split('?', 1)[0]

    return normalized