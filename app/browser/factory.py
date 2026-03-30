from __future__ import annotations

from app.browser.selenium_driver import SeleniumBrowser
from app.config.settings import Settings


def get_browser(settings: Settings, headless: bool = False) -> SeleniumBrowser:
    return SeleniumBrowser(settings=settings, headless=headless)