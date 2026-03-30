from __future__ import annotations

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote

from app.browser.factory import get_browser
from app.domain.models import CollectionTask, PlaceNormalized
from app.exceptions import CaptchaDetectedError
from app.sources.base import BaseSourceCollector
from app.sources.twogis import selectors
from app.sources.twogis.guards import is_twogis_captcha_page
from app.sources.twogis.parsers import parse_org_page
from app.storage.checkpoint_storage import CheckpointStorage
from app.utils.retry import retry_call, sleep_with_jitter
from app.utils.text import build_search_query
from app.utils.url import normalize_twogis_firm_url
from selenium.webdriver.common.by import By
from app.config.settings import Settings

logger = logging.getLogger(__name__)


class TwoGisCollector(BaseSourceCollector):
    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self.headless = self.settings.twogis_headless

    def _build_search_url(self, task: CollectionTask) -> str:
        query = build_search_query(task.category, task.location)
        logger.info('Built 2GIS search query: %s', query)
        return f'https://2gis.ru/search/{quote(query)}'

    def _ensure_not_blocked(self, browser) -> None:
        if is_twogis_captcha_page(browser):
            raise CaptchaDetectedError(
                f'2GIS returned captcha page: {browser.get_current_url()}'
            )

    def _collect_visible_urls(self, browser, seen_urls: set[str], ordered_urls: list[str]) -> int:
        links = browser.find_all_css(selectors.SEARCH_RESULTS_LINKS)

        for link in links:
            try:
                href = link.get_attribute('href')
            except Exception:
                continue

            if not href:
                continue

            normalized_url = normalize_twogis_firm_url(href)
            if not normalized_url:
                continue

            if normalized_url in seen_urls:
                continue

            seen_urls.add(normalized_url)
            ordered_urls.append(normalized_url)

        return len(ordered_urls)


    def _collect_search_urls(self, task: CollectionTask) -> list[str]:
        search_url = self._build_search_url(task)
        browser = get_browser(settings=self.settings, headless=self.headless) # 'twogis'

        try:
            browser.open(search_url)
            logger.info('Opened 2GIS search url: %s', browser.get_current_url())

            time.sleep(6)
            self._ensure_not_blocked(browser)

            seen_urls: set[str] = set()
            ordered_urls: list[str] = []

            page_index = 1
            visited_page_signatures: set[tuple[str, str]] = set()

            while True:
                self._ensure_not_blocked(browser)

                page_marker = self._get_current_page_marker(browser)
                first_url_before = self._get_first_result_url(browser)
                page_signature = (page_marker, first_url_before)

                if page_signature in visited_page_signatures:
                    logger.info('2GIS page signature already visited: %s', page_signature)
                    break

                visited_page_signatures.add(page_signature)

                prev_count = -1
                no_growth_rounds = 0

                for scroll_round in range(self.settings.twogis_scroll_attempts):
                    self._ensure_not_blocked(browser)

                    current_count = self._collect_visible_urls(browser, seen_urls, ordered_urls)
                    logger.info(
                        '2GIS page=%s scroll=%s collected=%s',
                        page_index,
                        scroll_round + 1,
                        current_count,
                    )

                    if task.max_items > 0 and current_count >= task.max_items:
                        urls = ordered_urls[:task.max_items]
                        logger.info(
                            'Prepared 2GIS firm urls for parsing: %s, total unique collected: %s',
                            len(urls),
                            len(ordered_urls),
                        )
                        return urls

                    if current_count == prev_count:
                        no_growth_rounds += 1
                    else:
                        no_growth_rounds = 0

                    if no_growth_rounds >= self.settings.twogis_no_growth_rounds:
                        break

                    prev_count = current_count

                    scrolled = self._scroll_results(browser)
                    if not scrolled:
                        logger.warning('2GIS scroll did not move')

                    time.sleep(self.settings.twogis_search_pause_seconds)

                moved = self._go_to_next_page(browser)
                if not moved:
                    break

                page_index += 1
                time.sleep(2)

            urls = ordered_urls[:task.max_items] if task.max_items > 0 else ordered_urls

            logger.info(
                'Prepared 2GIS firm urls for parsing: %s, total unique collected: %s',
                len(urls),
                len(ordered_urls),
            )
            return urls

        finally:
            browser.quit()

    def _parse_single_url(self, task: CollectionTask, url: str) -> PlaceNormalized:
        thread_name = threading.current_thread().name
        logger.info('2GIS worker %s started parsing url=%s', thread_name, url)

        browser = get_browser(settings=self.settings, headless=self.headless)
        try:
            item = retry_call(
                func=lambda: parse_org_page(browser, task, url),
                attempts=self.settings.parse_retry_attempts,
                min_seconds=self.settings.min_jitter_seconds,
                max_seconds=self.settings.max_jitter_seconds,
            )
            return item
        finally:
            browser.quit()

    def _parse_org_urls_parallel(self, task: CollectionTask, urls: list[str]) -> list[PlaceNormalized]:
        if not urls:
            return []

        checkpoint_storage = CheckpointStorage(self.settings.output_dir)
        checkpoint_file_name = f'twogis_checkpoint_{task.category.replace(" ", "_").lower()}.jsonl'

        items: list[PlaceNormalized] = []
        batch_to_flush: list[PlaceNormalized] = []

        with ThreadPoolExecutor(max_workers=self.settings.parse_workers) as executor:
            future_to_url = {
                executor.submit(self._parse_single_url, task, url): url
                for url in urls
            }

            for idx, future in enumerate(as_completed(future_to_url), start=1):
                url = future_to_url[future]

                try:
                    item = future.result()
                    items.append(item)
                    batch_to_flush.append(item)

                    logger.info(
                        'Parsed 2GIS item %s/%s successfully: %s',
                        idx,
                        len(urls),
                        url,
                    )

                    if len(batch_to_flush) >= self.settings.checkpoint_flush_every:
                        checkpoint_path = checkpoint_storage.append_items(
                            checkpoint_file_name,
                            batch_to_flush,
                        )
                        logger.info('2GIS checkpoint flushed to: %s', checkpoint_path)
                        batch_to_flush.clear()

                except Exception:
                    logger.exception('Failed to parse 2GIS org page: %s', url)

        if batch_to_flush:
            checkpoint_path = checkpoint_storage.append_items(checkpoint_file_name, batch_to_flush)
            logger.info('2GIS final checkpoint flushed to: %s', checkpoint_path)

        return items

    def collect(self, task: CollectionTask) -> list[PlaceNormalized]:
        logger.info(
            'Start collecting from 2GIS: category=%s, location=%s',
            task.category,
            task.location.model_dump(),
        )

        urls = self._collect_search_urls(task)
        items = self._parse_org_urls_parallel(task, urls)

        logger.info('Prepared parsed 2GIS org items: %s', len(items))
        return items

    def _get_current_page_marker(self, browser) -> str:
        pagination_root = self._get_pagination_root(browser)
        if pagination_root is None:
            return ''

        for selector in selectors.CURRENT_PAGE_CANDIDATES:
            try:
                elements = pagination_root.find_elements(By.CSS_SELECTOR, selector)
            except Exception:
                continue

            for element in elements:
                try:
                    text = (element.text or '').strip()
                    if text.isdigit():
                        return text
                except Exception:
                    continue

        return ''

    def _get_first_result_url(self, browser) -> str:
        try:
            links = browser.find_all_css(selectors.SEARCH_RESULTS_LINKS)
        except Exception:
            return ''

        for link in links:
            try:
                href = link.get_attribute('href') or ''
            except Exception:
                continue

            if href:
                normalized = normalize_twogis_firm_url(href)
                if normalized:
                    return normalized

        return ''

    def _get_pagination_root(self, browser):
        for selector in selectors.PAGINATION_ROOT_CANDIDATES:
            try:
                root = browser.find_css(selector)
            except Exception:
                continue

            try:
                page_links = root.find_elements(By.CSS_SELECTOR, 'a[href*="/page/"]')
                if page_links:
                    return root
            except Exception:
                continue

        return None

    def _safe_click(self, browser, element) -> bool:
        try:
            browser.driver.execute_script(
                'arguments[0].scrollIntoView({block: "center", inline: "center"});',
                element,
            )
            time.sleep(0.5)
            element.click()
            return True
        except Exception:
            try:
                browser.driver.execute_script('arguments[0].click();', element)
                return True
            except Exception:
                return False

    def _go_to_next_page(self, browser) -> bool:
        before_page = self._get_current_page_marker(browser)
        before_first_url = self._get_first_result_url(browser)

        pagination_root = self._get_pagination_root(browser)
        if pagination_root is None:
            logger.info('2GIS pagination root not found')
            return False

        current_page_num = int(before_page) if before_page.isdigit() else 0

        try:
            page_links = pagination_root.find_elements(By.CSS_SELECTOR, 'a[href*="/page/"]')
        except Exception:
            page_links = []

        numeric_candidates: list[tuple[int, object]] = []

        for element in page_links:
            try:
                text = (element.text or '').strip()
                href = (element.get_attribute('href') or '').strip()

                if not text.isdigit():
                    continue

                page_num = int(text)

                if page_num <= current_page_num:
                    continue

                if '/page/' not in href:
                    continue

                numeric_candidates.append((page_num, element))
            except Exception:
                continue

        if not numeric_candidates:
            logger.info('2GIS next page numeric candidates not found')
            return False

        numeric_candidates.sort(key=lambda x: x[0])
        target_page_num, target_element = numeric_candidates[0]

        logger.info('2GIS trying to switch from page %s to page %s', before_page or 'unknown', target_page_num)

        if not self._safe_click(browser, target_element):
            logger.warning('2GIS pagination click failed')
            return False

        started_at = time.time()
        while time.time() - started_at < self.settings.search_results_timeout:
            self._ensure_not_blocked(browser)

            after_page = self._get_current_page_marker(browser)
            after_first_url = self._get_first_result_url(browser)

            if after_page and after_page != before_page:
                return True

            if after_first_url and after_first_url != before_first_url:
                return True

            time.sleep(0.5)

        logger.warning('2GIS next page click did not change page state')
        return False


    def _scroll_results(self, browser) -> bool:
        def _get_signature() -> tuple[str | None, int]:
            try:
                links = browser.find_all_css(selectors.SEARCH_RESULTS_LINKS)
            except Exception:
                return None, 0

            if not links:
                return None, 0

            last_href = None
            try:
                last_href = normalize_twogis_firm_url(links[-1].get_attribute('href') or '')
            except Exception:
                pass

            return last_href, len(links)

        scroll_container = self._find_results_scroll_container(browser)

        if scroll_container is None:
            logger.warning('2GIS results scroll container not found')
            logger.warning('2GIS scroll did not move')
            return False

        try:
            before_top = browser.driver.execute_script(
                'return arguments[0].scrollTop;',
                scroll_container,
            )
            max_top = browser.driver.execute_script(
                'return arguments[0].scrollHeight - arguments[0].clientHeight;',
                scroll_container,
            )
            last_before, count_before = _get_signature()

            target_top = min(before_top + self.settings.twogis_scroll_pixels, max_top)

            browser.driver.execute_script(
                '''
                const el = arguments[0];
                const targetTop = arguments[1];

                el.scrollTop = targetTop;
                el.dispatchEvent(new Event('scroll', { bubbles: true }));
                ''',
                scroll_container,
                target_top,
            )

            time.sleep(1.2)

            after_top = browser.driver.execute_script(
                'return arguments[0].scrollTop;',
                scroll_container,
            )
            last_after, count_after = _get_signature()

            moved = (
                    after_top > before_top
                    or count_after > count_before
                    or last_after != last_before
            )

            if moved:
                logger.info(
                    '2GIS results scrolled: scrollTop %s -> %s, cards %s -> %s',
                    before_top,
                    after_top,
                    count_before,
                    count_after,
                )
                return True

            logger.warning(
                '2GIS container found but did not scroll: scrollTop %s -> %s, cards %s -> %s',
                before_top,
                after_top,
                count_before,
                count_after,
            )
            logger.warning('2GIS scroll did not move')
            return False
        except Exception:
            logger.warning('2GIS container scroll failed', exc_info=True)
            logger.warning('2GIS scroll did not move')
            return False

    def _find_results_scroll_container(self, browser):
        def _element_meta(element):
            try:
                return browser.driver.execute_script(
                    '''
                    const el = arguments[0];
                    if (!el) return null;

                    return {
                        tag: el.tagName,
                        className: el.className,
                        clientHeight: el.clientHeight,
                        scrollHeight: el.scrollHeight,
                        scrollTop: el.scrollTop
                    };
                    ''',
                    element,
                )
            except Exception:
                return None
        for selector in selectors.RESULTS_SCROLL_CONTAINER_CANDIDATES:
            try:
                containers = browser.find_all_css(selector)
            except Exception:
                continue

            for container in containers:
                try:
                    meta = browser.driver.execute_script(
                        '''
                        const el = arguments[0];
                        if (!el) return null;

                        const linksInside = el.querySelectorAll(arguments[1]).length;

                        return {
                            hasLinksInside: linksInside > 0,
                            clientHeight: el.clientHeight,
                            scrollHeight: el.scrollHeight,
                            scrollTop: el.scrollTop
                        };
                        ''',
                        container,
                        selectors.SEARCH_RESULTS_LINKS,
                    )

                    if (
                            meta
                            and meta['hasLinksInside']
                            and meta['scrollHeight'] > meta['clientHeight'] + 20
                    ):
                        logger.info(
                            '2GIS results scroll container found by selector: %s meta=%s',
                            selector,
                            _element_meta(container),
                        )
                        return container
                except Exception:
                    continue
        try:
            links = browser.find_all_css(selectors.SEARCH_RESULTS_LINKS)
        except Exception:
            links = []

        for link in links[:8]:
            try:
                container = browser.driver.execute_script(
                    '''
                    let el = arguments[0];
                    const linkSelector = arguments[1];

                    while (el) {
                        const hasEnoughHeight = el.scrollHeight > el.clientHeight + 20;
                        const linksInside = el.querySelectorAll(linkSelector).length;

                        if (hasEnoughHeight && linksInside >= 3) {
                            return el;
                        }

                        el = el.parentElement;
                    }

                    return null;
                    ''',
                    link,
                    selectors.SEARCH_RESULTS_LINKS,
                )

                if container is not None:
                    logger.info(
                        '2GIS results scroll container found by parent traversal meta=%s',
                        _element_meta(container),
                    )
                    return container
            except Exception:
                continue

        logger.warning('2GIS results scroll container not found')
        return None