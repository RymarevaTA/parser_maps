from __future__ import annotations

import logging
import time

from selenium import webdriver
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from app.browser.base import BaseBrowser
from app.config.settings import Settings

logger = logging.getLogger(__name__)


class SeleniumBrowser(BaseBrowser):
    def __init__(self, settings: Settings, headless: bool = False) -> None:
        self.settings = settings
        options = Options()

        if headless:
            options.add_argument('--headless=new')

        options.page_load_strategy = 'eager'
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--lang=ru-RU')
        options.add_argument('--disable-gpu')

        self.driver = webdriver.Chrome(options=options)
        self.driver.set_page_load_timeout(self.settings.page_load_timeout)
        self.driver.set_script_timeout(self.settings.page_load_timeout)

    def open(self, url: str) -> None:
        try:
            self.driver.get(url)
        except TimeoutException:
            logger.warning('Page load timeout for url=%s. Trying window.stop()', url)
            try:
                self.driver.execute_script('window.stop();')
            except Exception:
                logger.exception('Failed to stop page loading after timeout')

    def get_page_source(self) -> str:
        return self.driver.page_source

    def get_current_url(self) -> str:
        return self.driver.current_url

    def find_css(self, selector: str) -> WebElement:
        return self.driver.find_element(By.CSS_SELECTOR, selector)

    def find_all_css(self, selector: str) -> list[WebElement]:
        return self.driver.find_elements(By.CSS_SELECTOR, selector)

    def wait_for_css(self, selector: str, timeout: int | None = None) -> WebElement:
        wait_timeout = timeout or self.settings.element_timeout
        wait = WebDriverWait(self.driver, wait_timeout)
        return wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))

    def find_first_existing(self, selectors: list[str]) -> WebElement | None:
        for selector in selectors:
            elements = self.find_all_css(selector)
            if elements:
                return elements[0]
        return None

    def get_text_by_first_existing(self, selectors: list[str]) -> str | None:
        for selector in selectors:
            elements = self.find_all_css(selector)
            for element in elements:
                try:
                    text = (element.text or '').strip()
                    if text:
                        return text
                except StaleElementReferenceException:
                    continue
        return None

    def type_text(self, selector: str, text: str, clear_first: bool = True) -> None:
        element = self.wait_for_css(selector)

        if clear_first:
            try:
                element.clear()
            except Exception:
                pass

        element.send_keys(text)

    def click_css(self, selector: str) -> None:
        element = self.wait_for_css(selector)
        element.click()

    def press_enter(self, selector: str) -> None:
        element = self.wait_for_css(selector)
        element.send_keys(Keys.ENTER)

    def scroll_page(self, pixels: int = 1000) -> None:
        self.driver.execute_script(f'window.scrollBy(0, {pixels});')

    def scroll_element(self, selector: str, pixels: int = 1000) -> None:
        element = self.wait_for_css(selector)
        self.driver.execute_script(
            'arguments[0].scrollTop = arguments[0].scrollTop + arguments[1]',
            element,
            pixels,
        )

    def quit(self) -> None:
        self.driver.quit()

    def get_texts_by_css(self, selector: str) -> list[str]:
        texts: list[str] = []

        elements = self.find_all_css(selector)
        for element in elements:
            try:
                text = (element.text or '').strip()
                if text:
                    texts.append(text)
            except StaleElementReferenceException:
                continue

        return texts

    def get_attribute_values_by_css(self, selector: str, attribute: str) -> list[str]:
        values: list[str] = []

        elements = self.find_all_css(selector)
        for element in elements:
            try:
                value = (element.get_attribute(attribute) or '').strip()
                if value:
                    values.append(value)
            except StaleElementReferenceException:
                continue

        return values

    def get_body_text(self) -> str:
        try:
            body = self.driver.find_element(By.TAG_NAME, 'body')
            return (body.text or '').strip()
        except Exception:
            return ''

    def get_body_html(self) -> str:
        try:
            body = self.driver.find_element(By.TAG_NAME, 'body')
            return body.get_attribute('innerHTML') or ''
        except Exception:
            return ''

    def click_first_existing(self, selectors: list[str]) -> bool:
        for selector in selectors:
            elements = self.find_all_css(selector)
            for element in elements:
                try:
                    element.click()
                    return True
                except Exception:
                    continue
        return False

    def element_exists(self, selector: str) -> bool:
        try:
            elements = self.find_all_css(selector)
            return len(elements) > 0
        except Exception:
            return False

    def page_contains_text(self, text: str) -> bool:
        body_text = self.get_body_text()
        return text.lower() in body_text.lower()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)