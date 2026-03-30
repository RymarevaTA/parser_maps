from __future__ import annotations

import re
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from app.sources.twogis.selectors import ADDRESS_ROOT_SELECTORS, ADDRESS_SPAN_SELECTORS
from app.browser.base import BaseBrowser
from app.sources.twogis import selectors
from app.utils.parse import (
    extract_first_number,
    extract_float_number,
    extract_phones_from_text,
    extract_ratings_count_from_visible_text,
    normalize_phone,
)
from time import sleep

_WEBSITE_TEXT_RE = re.compile(
    r'^(?:www\.)?[a-z0-9][a-z0-9.-]{0,253}\.(ru|com|net|org|su|info|site|online|biz|rf|pro|рф)(?:/[\w\-./?%&=]*)?$',
    re.IGNORECASE,
)

_EXCLUDED_WEBSITE_TEXTS = {
    '2gis.ru',
    'vk.com',
    'ok.ru',
    't.me',
    'wa.me',
    'youtube.com',
    'youtu.be',
    'rutube.ru',
    'dzen.ru',
}

COORD_PATTERNS = [
    re.compile(r'"lat"\s*:\s*([0-9]+\.[0-9]+)\s*,\s*"lon"\s*:\s*([0-9]+\.[0-9]+)'),
    re.compile(r'"lon"\s*:\s*([0-9]+\.[0-9]+)\s*,\s*"lat"\s*:\s*([0-9]+\.[0-9]+)'),
    re.compile(r'"point"\s*:\s*\{\s*"lon"\s*:\s*([0-9]+\.[0-9]+)\s*,\s*"lat"\s*:\s*([0-9]+\.[0-9]+)'),
    re.compile(r'"coordinates"\s*:\s*\[\s*([0-9]+\.[0-9]+)\s*,\s*([0-9]+\.[0-9]+)\s*\]'),
]

SERVICE_LINE_RE = re.compile(
    r'^\d+\s+(филиал(?:ов|а)?|этаж(?:а|ей)?|офис(?:а|ов)?|подъезд(?:а|ов)?)$',
    re.IGNORECASE,
)

PHONE_LINE_RE = re.compile(r'^\+7')
EMAIL_LINE_RE = re.compile(r'@')

DOMAIN_RE = re.compile(
    r'(?<!@)\b(?:https?://)?(?:www\.)?([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:/[^\s]*)?)\b'
)

BAD_DOMAIN_RE = re.compile(
    r'(^|\.)(2gis\.[a-z.]+|vk\.com|hh\.ru|t\.me|telegram\.me|wa\.me|youtube\.com|rutube\.ru)$',
    re.IGNORECASE,
)

_STATUS_WORDS = ('открыто', 'закрыто', 'откроется', 'закроется', 'круглосуточно')

_TIME_RE = re.compile(r'\d{2}:\d{2}\s*[–-]\s*\d{2}:\d{2}')
_DAY_RE = re.compile(
    r'^(Пн|Вт|Ср|Чт|Пт|Сб|Вс|Воскресенье|Суббота|Ежедневно)(?:\s*[—–-]\s*(Пн|Вт|Ср|Чт|Пт|Сб|Вс))?$',
    re.IGNORECASE,
)


def _normalize_text(value: str) -> str:
    return (value or '').strip().lower()


def _is_website_text_candidate(text: str) -> bool:
    normalized = _normalize_text(text)

    if not normalized:
        return False

    if ' ' in normalized:
        return False

    if '@' in normalized:
        return False

    if normalized in _EXCLUDED_WEBSITE_TEXTS:
        return False

    if '2gis' in normalized:
        return False

    return bool(_WEBSITE_TEXT_RE.fullmatch(normalized))


def _body_lines(browser: BaseBrowser) -> list[str]:
    return [
        ' '.join(line.split()).strip()
        for line in browser.get_body_text().splitlines()
        if line and line.strip()
    ]


def _normalize_space(text: str) -> str:
    return ' '.join((text or '').split()).strip()

def _cleanup_address_line(text: str) -> str:
    text = _normalize_space(text)
    text = re.sub(r'\b\d+\s+филиал(?:ов|а)?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b\d+\s+этаж(?:а|ей)?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b\d+\s+офис(?:а|ов)?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b\d+\s+подъезд(?:а|ов)?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\s{2,}', ' ', text)
    return text.strip(' ,')


def _extract_domain_from_text(text: str) -> str | None:
    match = DOMAIN_RE.search(_normalize_space(text))
    if not match:
        return None

    candidate = match.group(1).strip().rstrip('/')
    lowered = candidate.lower()

    if '2gis.' in lowered:
        return None
    if lowered.startswith('redirect.'):
        return None
    if lowered.endswith('vk.com'):
        return None
    if lowered.endswith('hh.ru'):
        return None
    if 'telegram' in lowered or lowered.endswith('t.me'):
        return None

    return candidate

def _cleanup_inline_service_text(text: str) -> str:
    text = _normalize_space(text)
    text = re.sub(r'\b\d+\s+филиал(?:ов|а)?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b\d+\s+этаж(?:а|ей)?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b\d+\s+офис(?:а|ов)?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\b\d+\s+подъезд(?:а|ов)?\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\s{2,}', ' ', text)
    return text.strip(' ,')


def _is_domain_candidate(text: str) -> bool:
    if not text:
        return False

    match = DOMAIN_RE.search(text)
    if not match:
        return False

    domain = match.group(1).strip().rstrip('/')
    lowered = domain.lower()

    if BAD_DOMAIN_RE.search(lowered):
        return False

    if lowered.startswith('redirect.'):
        return False

    return True


def _extract_domain_candidate(text: str) -> str | None:
    match = DOMAIN_RE.search(_normalize_space(text))
    if not match:
        return None

    domain = match.group(1).strip().rstrip('/')
    lowered = domain.lower()

    if BAD_DOMAIN_RE.search(lowered):
        return None

    if lowered.startswith('redirect.'):
        return None

    return domain


def extract_name(browser: BaseBrowser) -> str | None:
    return browser.get_text_by_first_existing(selectors.ORG_NAME_CANDIDATES)

def _clean_text(value: str) -> str:
    return (value or '').replace('\xa0', ' ').replace('\u200b', '').strip()

def _read_nonempty_text(driver, element) -> str:
    variants = [
        element.text,
        driver.execute_script('return arguments[0].innerText;', element),
        driver.execute_script('return arguments[0].textContent;', element),
    ]

    for value in variants:
        text = (value or '').replace('\xa0', ' ').replace('\u200b', '').strip()
        if text:
            return text

    return ''

def _wait_for_address_content(driver, timeout: int = 4) -> None:
    def _is_ready(d):
        try:
            blocks = d.find_elements(By.CSS_SELECTOR, 'div._49kxlr')
        except Exception:
            return False

        for block in blocks:
            try:
                links = block.find_elements(By.CSS_SELECTOR, 'a._2lcm958')
                regions = block.find_elements(By.CSS_SELECTOR, 'div._1p8iqzw')
            except Exception:
                continue

            for link in links:
                try:
                    href = (link.get_attribute('href') or '').strip()
                    text = _read_nonempty_text(d, link)
                    if '/geo/' in href and text:
                        return True
                except Exception:
                    continue

            for region in regions:
                try:
                    text = _read_nonempty_text(d, region)
                    if text:
                        return True
                except Exception:
                    continue

        return False

    WebDriverWait(driver, timeout).until(_is_ready)

def extract_address(browser: BaseBrowser) -> str | None:
    try:
        driver = browser.driver

        def clean(text: str) -> str:
            return (text or '').replace('\xa0', ' ').replace('\u200b', '').strip()

        def read_text(element) -> str:
            variants = [
                element.text,
                driver.execute_script('return arguments[0].innerText;', element),
                driver.execute_script('return arguments[0].textContent;', element),
            ]

            for value in variants:
                text = clean(value)
                if text:
                    return text

            return ''

        # даём странице шанс дорисовать адресный блок
        try:
            _wait_for_address_content(driver, timeout=4)
        except Exception:
            pass

        # 1. основной способ: перебираем все root-кандидаты
        for selector in ADDRESS_ROOT_SELECTORS:
            try:
                roots = driver.find_elements(By.CSS_SELECTOR, selector)
            except Exception:
                continue

            for root in roots:
                parts: list[str] = []

                # верхняя строка адреса
                for span_selector in ADDRESS_SPAN_SELECTORS:
                    try:
                        spans = root.find_elements(By.CSS_SELECTOR, span_selector)
                    except Exception:
                        continue

                    for el in spans:
                        text = read_text(el)
                        if not text:
                            continue

                        lowered = text.lower()
                        if 'филиал' in lowered:
                            continue
                        if 'показать вход' in lowered:
                            continue

                        parts.append(text)

                # нижняя строка района / города / индекса
                try:
                    region_blocks = root.find_elements(By.CSS_SELECTOR, 'div._1p8iqzw')
                except Exception:
                    region_blocks = []

                for region in region_blocks:
                    region_text = read_text(region)
                    if region_text:
                        parts.append(region_text)

                deduped = []
                seen = set()
                for part in parts:
                    if part in seen:
                        continue
                    seen.add(part)
                    deduped.append(part)

                if deduped:
                    return ', '.join(deduped)

        # 2. fallback: ищем адресный блок по geo-ссылке
        try:
            blocks = driver.find_elements(By.CSS_SELECTOR, 'div._49kxlr')
        except Exception:
            blocks = []

        for block in blocks:
            street = None
            region = None

            try:
                links = block.find_elements(By.CSS_SELECTOR, 'a._2lcm958')
            except Exception:
                links = []

            for link in links:
                href = clean(link.get_attribute('href') or '')
                text = read_text(link)

                if not text:
                    continue

                if '/geo/' in href:
                    street = text
                    break

            try:
                region_blocks = block.find_elements(By.CSS_SELECTOR, 'div._1p8iqzw')
            except Exception:
                region_blocks = []

            for region_block in region_blocks:
                text = read_text(region_block)
                if text:
                    region = text
                    break

            if street and region:
                return f'{street}, {region}'
            if street:
                return street

    except Exception:
        return None

    return None

def extract_coordinates(browser: BaseBrowser) -> tuple[float | None, float | None]:
    body_html = browser.get_body_html()
    for pattern in COORD_PATTERNS:
        match = pattern.search(body_html)
        if not match:
            continue

        first = float(match.group(1))
        second = float(match.group(2))

        if 40 <= first <= 90 and 20 <= second <= 180:
            return first, second

        if 20 <= first <= 180 and 40 <= second <= 90:
            return second, first

    return None, None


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
    driver = browser.driver

    for selector in selectors.WEBSITE_TEXT_BLOCK_CANDIDATES:
        try:
            blocks = driver.find_elements(By.CSS_SELECTOR, selector)
        except Exception:
            continue

        if not blocks:
            continue

        for block in blocks[:5]:
            try:
                sleep(0.2)
                links = block.find_elements(By.CSS_SELECTOR, 'a')
            except Exception:
                continue

            for link in links:
                try:
                    text = (link.text or '').strip()
                    if not text:
                        text = (
                            driver.execute_script('return arguments[0].innerText;', link) or ''
                        ).strip()
                    if not text:
                        text = (
                            driver.execute_script('return arguments[0].textContent;', link) or ''
                        ).strip()

                    if _is_website_text_candidate(text):
                        return text
                except Exception:
                    continue

    return None

def extract_rating(browser: BaseBrowser) -> float | None:
    for selector in selectors.RATING_CANDIDATES:
        texts = browser.get_texts_by_css(selector)
        for text in texts:
            rating = extract_float_number(text)
            if rating is not None:
                return rating

    return extract_float_number(browser.get_body_text())


def extract_ratings_count(browser: BaseBrowser) -> int | None:
    for selector in selectors.RATINGS_COUNT_CANDIDATES:
        texts = browser.get_texts_by_css(selector)
        for text in texts:
            cleaned = _normalize_space(text)
            if 'оцен' not in cleaned.lower():
                continue

            value = extract_first_number(cleaned)
            if value is not None:
                return value

    return extract_ratings_count_from_visible_text(browser.get_body_text())


def extract_reviews_count(browser: BaseBrowser) -> int | None:
    for selector in selectors.REVIEWS_CANDIDATES:
        texts = browser.get_texts_by_css(selector)
        for text in texts:
            value = extract_first_number(text)
            if value is not None:
                return value

    body_text = browser.get_body_text()
    match = re.search(r'Отзывы\s+(\d+)', body_text, re.IGNORECASE)
    if match:
        return int(match.group(1))

    return None

def _clean_text(value: str) -> str:
    return (value or '').replace('\u200b', '').strip()


def _split_lines(text: str) -> list[str]:
    return [_clean_text(part) for part in text.split('\n') if _clean_text(part)]


def _get_element_lines(driver, element) -> list[str]:
    text = _clean_text(element.text or '')
    if text:
        return _split_lines(text)

    inner_text = _clean_text(driver.execute_script('return arguments[0].innerText;', element) or '')
    if inner_text:
        return _split_lines(inner_text)

    text_content = _clean_text(driver.execute_script('return arguments[0].textContent;', element) or '')
    if text_content:
        return _split_lines(text_content)

    return []


def _is_status_line(line: str) -> bool:
    lowered = line.lower()
    return any(word in lowered for word in _STATUS_WORDS)


def _extract_status_from_lines(lines: list[str]) -> str | None:
    status_lines = []
    for line in lines:
        if _is_status_line(line) and line not in status_lines:
            status_lines.append(line)

    if not status_lines:
        return None

    return '. '.join(status_lines)


def _extract_hours_from_expanded_block(block, driver) -> list[str]:
    result = []

    try:
        day_elements = block.find_elements(By.CSS_SELECTOR, 'div._6odjfl')
    except Exception:
        day_elements = []

    try:
        time_elements = block.find_elements(By.CSS_SELECTOR, 'div._1jh072e, div._7vvpdv bdo')
    except Exception:
        time_elements = []

    day_lines = []
    for el in day_elements:
        for line in _get_element_lines(driver, el):
            if _DAY_RE.match(line) and line not in day_lines:
                day_lines.append(line)

    time_lines = []
    for el in time_elements:
        for line in _get_element_lines(driver, el):
            if _TIME_RE.search(line) and line not in time_lines:
                time_lines.append(line)

    if day_lines and time_lines:
        pair_count = min(len(day_lines), len(time_lines))
        for i in range(pair_count):
            result.append(f'{day_lines[i]}, {time_lines[i]}')
        return result

    # fallback: если структура другая
    try:
        raw_lines = _get_element_lines(driver, block)
    except Exception:
        raw_lines = []

    filtered = []
    for line in raw_lines:
        if _is_status_line(line):
            continue
        if _DAY_RE.match(line) or _TIME_RE.search(line):
            filtered.append(line)

    # склейка "день + время"
    merged = []
    i = 0
    while i < len(filtered):
        current = filtered[i]

        if _DAY_RE.match(current) and i + 1 < len(filtered) and _TIME_RE.search(filtered[i + 1]):
            merged.append(f'{current}, {filtered[i + 1]}')
            i += 2
            continue

        if _TIME_RE.search(current):
            merged.append(current)

        i += 1

    return list(dict.fromkeys(merged))


def extract_opening_info(browser) -> tuple[str | None, list[str]]:
    driver = browser.driver

    try:
        status_blocks = driver.find_elements(By.CSS_SELECTOR, 'div._49kxlr')
    except Exception:
        return None, []

    for block in status_blocks:
        try:
            lines = _get_element_lines(driver, block)
            if not lines:
                continue

            if not any(_is_status_line(line) for line in lines):
                continue

            opening_status = _extract_status_from_lines(lines)

            # проверяем, есть ли кнопка раскрытия
            try:
                expand_buttons = block.find_elements(By.CSS_SELECTOR, 'div._z3fqkm')
            except Exception:
                expand_buttons = []

            if expand_buttons:
                try:
                    driver.execute_script(
                        'arguments[0].scrollIntoView({block: "center"});',
                        block,
                    )
                    sleep(0.2)

                    try:
                        expand_buttons[0].click()
                    except Exception:
                        driver.execute_script('arguments[0].click();', expand_buttons[0])

                    sleep(0.5)
                except Exception:
                    pass

                # ищем раскрытый блок расписания рядом
                expanded_hours = []

                try:
                    expanded_blocks = driver.find_elements(By.CSS_SELECTOR, 'div._bt4zwr')
                except Exception:
                    expanded_blocks = []

                for expanded_block in expanded_blocks:
                    hours = _extract_hours_from_expanded_block(expanded_block, driver)
                    if hours:
                        expanded_hours.extend(hours)

                expanded_hours = list(dict.fromkeys(expanded_hours))
                if expanded_hours:
                    return opening_status, expanded_hours

            # fallback: без раскрытия
            opening_hours = []
            if lines:
                last_line = lines[-1]
                if (
                    last_line
                    and not _is_status_line(last_line)
                    and (_TIME_RE.search(last_line) or 'ежедневно' in last_line.lower())
                ):
                    opening_hours = [last_line]

            return opening_status, opening_hours

        except Exception:
            continue

    return None, []