from __future__ import annotations

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.browser.factory import get_browser
from app.domain.models import CollectionTask, PlaceNormalized
from app.sources.base import BaseSourceCollector
from app.sources.yandex import selectors
from app.sources.yandex.parsers import parse_org_page
from app.storage.checkpoint_storage import CheckpointStorage
from app.utils.retry import retry_call, sleep_with_jitter
from app.utils.text import build_search_query
from app.utils.url import normalize_yandex_org_url
from app.config.settings import Settings

logger = logging.getLogger(__name__)


class YandexCollector(BaseSourceCollector):
    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self.headless = self.settings.yandex_headless

    def _collect_search_urls(self, task: CollectionTask) -> list[str]:
        query = build_search_query(task.category, task.location)
        logger.info('Built Yandex search query: %s', query)

        browser = get_browser(settings=self.settings, headless=self.headless)

        try:
            browser.open('https://yandex.ru/maps/?lang=ru_RU')
            logger.info('Opened Yandex Maps: %s', browser.get_current_url())

            browser.wait_for_css(selectors.SEARCH_INPUT)
            browser.type_text(selectors.SEARCH_INPUT, query)
            browser.press_enter(selectors.SEARCH_INPUT)

            time.sleep(5)

            seen_urls: set[str] = set()
            ordered_urls: list[str] = []

            prev_count = 0
            no_growth_rounds = 0

            for i in range(self.settings.yandex_scroll_attempts):
                links = browser.find_all_css(selectors.SEARCH_RESULTS_LINKS)

                for link in links:
                    href = link.get_attribute('href')
                    if not href:
                        continue

                    normalized_url = normalize_yandex_org_url(href)
                    if not normalized_url:
                        continue

                    if normalized_url in seen_urls:
                        continue

                    seen_urls.add(normalized_url)
                    ordered_urls.append(normalized_url)

                current_count = len(ordered_urls)
                logger.info('Scroll %s: collected=%s', i, current_count)

                if current_count == prev_count:
                    no_growth_rounds += 1
                else:
                    no_growth_rounds = 0

                if no_growth_rounds >= self.settings.yandex_no_growth_rounds:
                    logger.info('No growth detected, stopping scroll')
                    break

                prev_count = current_count

                try:
                    browser.scroll_element(selectors.RESULTS_SCROLL_CONTAINER, self.settings.yandex_scroll_pixels)
                except Exception:
                    logger.warning('Failed to scroll container, fallback to window scroll')
                    browser.scroll_page(self.settings.yandex_scroll_pixels)

                sleep_with_jitter(self.settings.min_jitter_seconds, self.settings.max_jitter_seconds + 1.0)

            if task.max_items > 0:
                urls = ordered_urls[:task.max_items]
            else:
                urls = ordered_urls

            logger.info(
                'Prepared canonical org urls for parsing: %s, total unique collected: %s',
                len(urls),
                len(ordered_urls),
            )
            return urls

        finally:
            browser.quit()

    def _parse_single_url(self, task: CollectionTask, url: str) -> PlaceNormalized:
        thread_name = threading.current_thread().name
        logger.info('Worker %s started parsing url=%s', thread_name, url)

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
        checkpoint_file_name = f'yandex_checkpoint_{task.category.replace(" ", "_").lower()}.jsonl'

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
                        'Parsed item %s/%s successfully: %s',
                        idx,
                        len(urls),
                        url,
                    )

                    if len(batch_to_flush) >= self.settings.checkpoint_flush_every:
                        checkpoint_path = checkpoint_storage.append_items(checkpoint_file_name, batch_to_flush)
                        logger.info('Checkpoint flushed to: %s', checkpoint_path)
                        batch_to_flush.clear()

                except Exception:
                    logger.exception('Failed to parse Yandex org page: %s', url)

        if batch_to_flush:
            checkpoint_path = checkpoint_storage.append_items(checkpoint_file_name, batch_to_flush)
            logger.info('Final checkpoint flushed to: %s', checkpoint_path)

        return items

    def collect(self, task: CollectionTask) -> list[PlaceNormalized]:
        logger.info(
            'Start collecting from Yandex: category=%s, location=%s',
            task.category,
            task.location.model_dump(),
        )

        urls = self._collect_search_urls(task)
        items = self._parse_org_urls_parallel(task, urls)

        logger.info('Prepared parsed org items: %s', len(items))
        return items