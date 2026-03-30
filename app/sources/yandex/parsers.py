from __future__ import annotations

import logging
import time

from app.browser.base import BaseBrowser
from app.domain.enums import SourceType
from app.domain.models import CollectionTask, PlaceNormalized
from app.sources.yandex.extractors import (
    extract_address,
    extract_categories,
    extract_coordinates,
    extract_inn,
    extract_legal_name,
    extract_name,
    extract_opening_hours,
    extract_opening_status,
    extract_phones,
    extract_rating,
    extract_ratings_count,
    extract_reviews_count,
    extract_website,
)

logger = logging.getLogger(__name__)


def wait_until_org_loaded(browser: BaseBrowser, timeout_seconds: int = 8) -> None:
    started_at = time.time()

    while time.time() - started_at < timeout_seconds:
        name = extract_name(browser)
        if name:
            return
        time.sleep(0.5)


def parse_org_page(browser: BaseBrowser, task: CollectionTask, url: str) -> PlaceNormalized:
    browser.open(url)
    wait_until_org_loaded(browser)

    current_url = browser.get_current_url()

    name = extract_name(browser)
    address = extract_address(browser)
    lat, lon = extract_coordinates(browser)

    phones = extract_phones(browser)
    website = extract_website(browser)

    opening_status = extract_opening_status(browser)
    opening_hours = extract_opening_hours(browser)

    rating = extract_rating(browser)
    ratings_count = extract_ratings_count(browser)
    reviews_count = extract_reviews_count(browser)

    inn = extract_inn(browser)
    legal_name = extract_legal_name(browser)

    categories = extract_categories(browser)

    logger.info(
        'Parsed org page: url=%s, name=%s, address=%s, lat=%s, lon=%s, phones=%s, rating=%s, ratings_count=%s, reviews=%s',
        url,
        name,
        address,
        lat,
        lon,
        len(phones),
        rating,
        ratings_count,
        reviews_count,
    )

    return PlaceNormalized(
        source=SourceType.YANDEX,
        source_place_id=None,
        url=current_url or url,
        name=name or 'Unknown name',
        category=task.category,
        address=address,
        lat=lat,
        lon=lon,
        legal_name=legal_name,
        inn=inn,
        phones=phones,
        website=website,
        opening_status=opening_status,
        opening_hours=opening_hours,
        rating=rating,
        ratings_count=ratings_count,
        reviews_count=reviews_count,
        categories=categories,
        region=task.location.region,
        city=task.location.city,
        district=task.location.district,
        raw_payload={
            'stage': 'org_page',
            'parsed_name': name,
            'parsed_address': address,
            'parsed_lat': lat,
            'parsed_lon': lon,
            'parsed_phones': phones,
            'parsed_website': website,
            'parsed_opening_status': opening_status,
            'parsed_opening_hours': opening_hours,
            'parsed_rating': rating,
            'parsed_ratings_count': ratings_count,
            'parsed_reviews_count': reviews_count,
            'parsed_legal_name': legal_name,
            'parsed_inn': inn,
            'parsed_categories': categories,
        },
    )