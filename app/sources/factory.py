from __future__ import annotations

from app.config.settings import Settings
from app.domain.enums import SourceType
from app.sources.base import BaseSourceCollector
from app.sources.twogis.collector import TwoGisCollector
from app.sources.yandex.collector import YandexCollector


def get_source_collector(
    source: SourceType,
    settings: Settings,
) -> BaseSourceCollector:
    if source == SourceType.TWOGIS:
        return TwoGisCollector(settings)

    if source == SourceType.YANDEX:
        return YandexCollector(settings)

    raise ValueError(f'Unsupported source: {source}')