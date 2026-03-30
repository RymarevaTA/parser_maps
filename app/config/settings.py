from __future__ import annotations

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = BASE_DIR / 'output'


class Settings:
    app_name: str = 'parser_maps'
    output_dir: Path = OUTPUT_DIR
    log_level: str = 'INFO'

    twogis_headless: bool = False
    yandex_headless: bool = True

    page_load_timeout: int = 45
    element_timeout: int = 15
    search_results_timeout: int = 25

    yandex_scroll_attempts: int = 1250
    yandex_scroll_pixels: int = 1500
    yandex_no_growth_rounds: int = 3

    twogis_scroll_attempts: int = 1250
    twogis_scroll_pixels: int = 1600
    twogis_no_growth_rounds: int = 4
    twogis_open_pause_seconds: float = 3.0
    twogis_search_pause_seconds: float = 4.0
    twogis_card_load_timeout: int = 10

    parse_workers: int = 2 # кол-во параллельных запросов
    parse_retry_attempts: int = 2
    min_jitter_seconds: float = 0.3
    max_jitter_seconds: float = 1.0

    checkpoint_flush_every: int = 10


settings = Settings()
settings.output_dir.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    return settings