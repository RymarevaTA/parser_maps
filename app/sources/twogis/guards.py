from __future__ import annotations

from app.browser.base import BaseBrowser


def is_twogis_captcha_page(browser: BaseBrowser) -> bool:
    current_url = browser.get_current_url().lower()
    body_text = browser.get_body_text().lower()


    if 'captcha.2gis.ru' in current_url:
        return True

    if '/captcha/' in current_url:
        return True


    visible_markers = [
        'подтвердите, что вы не робот',
        'prove you are human',
        'i am not a robot',
        'не робот',
        'капча',
    ]

    return any(marker in body_text for marker in visible_markers)