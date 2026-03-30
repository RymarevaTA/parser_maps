from __future__ import annotations

import re


PHONE_PATTERN = re.compile(r'\+7[\s(.-]*\d{3}[\s).-]*\d{3}[\s.-]*\d{2}[\s.-]*\d{2}')
INN_PATTERN = re.compile(r'\b(?:ИНН|INN)\s*[:№]?\s*(\d{10,12})\b', re.IGNORECASE)

RATING_PATTERNS = [
    re.compile(r'Рейтинг\s*([1-5](?:[.,]\d)?)', re.IGNORECASE),
    re.compile(r'Rating\s*([1-5](?:[.,]\d)?)', re.IGNORECASE),
]

RATINGS_COUNT_PATTERNS = [
    re.compile(r'(\d+)\s+оцен(?:ок|ка|ки)\b', re.IGNORECASE),
    re.compile(r'(\d+)\s+ratings?\b', re.IGNORECASE),
]

REVIEWS_COUNT_PATTERNS = [
    re.compile(r'(\d+)\s+отзыв(?:ов|а)?\b', re.IGNORECASE),
    re.compile(r'(\d+)\s+reviews?\b', re.IGNORECASE),
]

OPEN_STATUS_PATTERNS = [
    re.compile(r'круглосуточно', re.IGNORECASE),
    re.compile(r'закрыто до\s*[0-2]?\d[:.][0-5]\d', re.IGNORECASE),
    re.compile(r'открыто до\s*[0-2]?\d[:.][0-5]\d', re.IGNORECASE),

    re.compile(r'Open 24 hours', re.IGNORECASE),
    re.compile(r'Closed until [0-2]?\d[:.][0-5]\d(?:\s?[AP]M)?', re.IGNORECASE),
    re.compile(r'Open until [0-2]?\d[:.][0-5]\d(?:\s?[AP]M)?', re.IGNORECASE),
]


def normalize_phone(phone: str) -> str:
    cleaned = re.sub(r'[^\d+]', '', phone)

    if cleaned.startswith('8') and len(cleaned) == 11:
        cleaned = '+7' + cleaned[1:]
    elif cleaned.startswith('7') and len(cleaned) == 11:
        cleaned = '+' + cleaned
    elif cleaned.startswith('9') and len(cleaned) == 10:
        cleaned = '+7' + cleaned

    return cleaned


def extract_phones_from_text(text: str) -> list[str]:
    raw = PHONE_PATTERN.findall(text)
    normalized = [normalize_phone(x) for x in raw if x.strip()]
    return list(dict.fromkeys(x for x in normalized if x))


def extract_rating_from_visible_text(text: str) -> float | None:
    for pattern in RATING_PATTERNS:
        match = pattern.search(text)
        if match:
            value = match.group(1).replace(',', '.')
            try:
                return float(value)
            except ValueError:
                continue
    return None


def extract_ratings_count_from_visible_text(text: str) -> int | None:
    for pattern in RATINGS_COUNT_PATTERNS:
        match = pattern.search(text)
        if match:
            return int(match.group(1))
    return None


def extract_reviews_count_from_visible_text(text: str) -> int | None:
    for pattern in REVIEWS_COUNT_PATTERNS:
        match = pattern.search(text)
        if match:
            return int(match.group(1))
    return None


def extract_opening_status_from_visible_text(text: str) -> str | None:
    for pattern in OPEN_STATUS_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(0).strip()
    return None


def extract_inn_from_text(text: str) -> str | None:
    match = INN_PATTERN.search(text)
    if not match:
        return None
    return match.group(1)

def extract_first_number(text: str) -> int | None:
    match = re.search(r'(\d+)', text)
    if not match:
        return None
    return int(match.group(1))

def extract_float_number(text: str) -> float | None:
    match = re.search(r'([1-5](?:[.,]\d)?)', text)
    if not match:
        return None

    try:
        return float(match.group(1).replace(',', '.'))
    except ValueError:
        return None