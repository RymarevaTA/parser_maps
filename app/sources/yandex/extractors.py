from __future__ import annotations

import time

from selenium.webdriver.common.by import By
from selenium.common.exceptions import StaleElementReferenceException

from app.browser.base import BaseBrowser
from app.sources.yandex import selectors
from app.utils.geo import extract_coordinates_from_href, extract_coordinates_from_html
from app.utils.parse import (
    extract_inn_from_text,
    extract_opening_status_from_visible_text,
    extract_phones_from_text,
    extract_rating_from_visible_text,
    extract_ratings_count_from_visible_text,
    extract_reviews_count_from_visible_text,
    normalize_phone,
)


def extract_name(browser: BaseBrowser) -> str | None:
    return browser.get_text_by_first_existing(selectors.ORG_NAME_CANDIDATES)


def extract_address(browser: BaseBrowser) -> str | None:
    return browser.get_text_by_first_existing(selectors.ADDRESS_CANDIDATES)


def extract_coordinates(browser: BaseBrowser) -> tuple[float | None, float | None]:
    for selector in selectors.COORDINATE_LINK_CANDIDATES:
        hrefs = browser.get_attribute_values_by_css(selector, 'href')
        for href in hrefs:
            lat, lon = extract_coordinates_from_href(href)
            if lat is not None and lon is not None:
                return lat, lon

    html = browser.get_body_html()
    return extract_coordinates_from_html(html)


def extract_phones(browser: BaseBrowser) -> list[str]:
    phones: list[str] = []

    tel_hrefs = browser.get_attribute_values_by_css('a[href^="tel:"]', 'href')
    for href in tel_hrefs:
        phone = href.replace('tel:', '').strip()
        phone = normalize_phone(phone)
        if phone:
            phones.append(phone)

    visible_text = browser.get_body_text()
    phones.extend(extract_phones_from_text(visible_text))

    return list(dict.fromkeys(phone for phone in phones if phone))


def extract_website(browser: BaseBrowser) -> str | None:
    for selector in selectors.WEBSITE_CANDIDATES:
        hrefs = browser.get_attribute_values_by_css(selector, 'href')
        texts = browser.get_texts_by_css(selector)

        for text in texts:
            cleaned = text.strip()
            if '.' in cleaned and 'yandex' not in cleaned.lower():
                return cleaned

        for href in hrefs:
            if href.startswith('http') and 'yandex' not in href.lower():
                return href

    return None


def extract_rating(browser: BaseBrowser) -> float | None:
    visible_text = browser.get_body_text()
    return extract_rating_from_visible_text(visible_text)


def extract_ratings_count(browser: BaseBrowser) -> int | None:
    visible_text = browser.get_body_text()
    return extract_ratings_count_from_visible_text(visible_text)


def extract_reviews_count(browser: BaseBrowser) -> int | None:
    visible_text = browser.get_body_text()
    return extract_reviews_count_from_visible_text(visible_text)


def extract_opening_status(browser: BaseBrowser) -> str | None:
    visible_text = browser.get_body_text()
    return extract_opening_status_from_visible_text(visible_text)


def expand_opening_hours(browser: BaseBrowser) -> bool:
    clicked = browser.click_first_existing(selectors.SCHEDULE_EXPAND_CANDIDATES)
    if clicked:
        time.sleep(1.0)
    return clicked


def extract_opening_hours(browser: BaseBrowser) -> list[str]:
    """
    Подробный график берём только из DOM-блока business-working-intervals-view.
    """
    results: list[str] = []

    expand_opening_hours(browser)

    if not browser.element_exists(selectors.WORKING_INTERVALS_ROOT):
        return results

    driver = browser.driver  # type: ignore[attr-defined]

    try:
        items = driver.find_elements(By.CSS_SELECTOR, selectors.WORKING_INTERVALS_ITEMS)
    except Exception:
        return results

    for item in items:
        try:
            day_el = item.find_element(By.CSS_SELECTOR, selectors.WORKING_INTERVAL_DAY)
            interval_els = item.find_elements(By.CSS_SELECTOR, selectors.WORKING_INTERVAL_VALUE)

            day = (day_el.text or '').strip()
            intervals = [(el.text or '').strip() for el in interval_els if (el.text or '').strip()]

            if not day:
                continue

            if intervals:
                value = f'{day}: {", ".join(intervals)}'
            else:
                value = f'{day}: нет данных'

            if value not in results:
                results.append(value)

        except StaleElementReferenceException:
            continue
        except Exception:
            continue

    return results


def extract_inn(browser: BaseBrowser) -> str | None:
    visible_text = browser.get_body_text()
    return extract_inn_from_text(visible_text)


def extract_legal_name(browser: BaseBrowser) -> str | None:
    visible_text = browser.get_body_text()

    markers = ['Legal name', 'Юридическое лицо', 'Company details', 'Реквизиты']
    for marker in markers:
        if marker in visible_text:
            start = visible_text.find(marker)
            fragment = visible_text[start:start + 250].strip()
            return fragment

    return None


def extract_categories(browser: BaseBrowser) -> list[str]:
    visible_text = browser.get_body_text()

    categories: list[str] = []
    known_candidates = [
        'Car service, auto repair',
        'Auto body repair',
        'Car window tinting',
        'Auto parts store',
        'Car wash',
        'Filling station',
        'Автосервис',
        'Ремонт АКПП',
        'Автомойка',
        'Магазин автозапчастей',
        'АЗС',
    ]

    for candidate in known_candidates:
        if candidate in visible_text and candidate not in categories:
            categories.append(candidate)

    return categories