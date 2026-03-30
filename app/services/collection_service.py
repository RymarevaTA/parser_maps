from __future__ import annotations

import logging

from app.config.settings import Settings, get_settings
from app.domain.models import CollectionResult, CollectionTask
from app.sources.factory import get_source_collector

logger = logging.getLogger(__name__)


class CollectionService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def collect(self, task: CollectionTask) -> CollectionResult:
        logger.info(
            'Run collection task: source=%s, category=%s, city=%s',
            task.source.value,
            task.category,
            task.location.city,
        )

        collector = get_source_collector(task.source, self.settings)
        items = collector.collect(task)

        result = CollectionResult(
            task=task,
            total_found=len(items),
            items=items,
        )

        logger.info('Collection completed: total_found=%s', result.total_found)
        return result