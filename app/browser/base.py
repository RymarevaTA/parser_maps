from __future__ import annotations

from abc import ABC, abstractmethod
from selenium.webdriver.remote.webelement import WebElement


class BaseBrowser(ABC):
    @abstractmethod
    def open(self, url: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_page_source(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_current_url(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def find_css(self, selector: str) -> WebElement:
        raise NotImplementedError

    @abstractmethod
    def find_all_css(self, selector: str) -> list[WebElement]:
        raise NotImplementedError

    @abstractmethod
    def wait_for_css(self, selector: str, timeout: int | None = None) -> WebElement:
        raise NotImplementedError

    @abstractmethod
    def find_first_existing(self, selectors: list[str]) -> WebElement | None:
        raise NotImplementedError

    @abstractmethod
    def get_text_by_first_existing(self, selectors: list[str]) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def type_text(self, selector: str, text: str, clear_first: bool = True) -> None:
        raise NotImplementedError

    @abstractmethod
    def click_css(self, selector: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def press_enter(self, selector: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def scroll_page(self, pixels: int = 1000) -> None:
        raise NotImplementedError

    @abstractmethod
    def scroll_element(self, selector: str, pixels: int = 1000) -> None:
        raise NotImplementedError

    @abstractmethod
    def quit(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_texts_by_css(self, selector: str) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def get_attribute_values_by_css(self, selector: str, attribute: str) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def get_body_text(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_body_html(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def click_first_existing(self, selectors: list[str]) -> bool:
        raise NotImplementedError

    @abstractmethod
    def element_exists(self, selector: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def page_contains_text(self, text: str) -> bool:
        raise NotImplementedError