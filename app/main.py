from __future__ import annotations

import logging
import sys

from app.cli.commands import parse_task_from_args
from app.config.logging import setup_logging
from app.config.settings import settings
from app.services.collection_service import CollectionService
from app.storage.file_storage import FileStorage

logger = logging.getLogger(__name__)


def main() -> int:
    setup_logging(settings.log_level)

    try:
        task = parse_task_from_args()
        logger.info('Parsed task successfully')

        service = CollectionService(settings=settings)
        storage = FileStorage(settings.output_dir)

        result = service.collect(task)
        file_path = storage.save_result(result)

        logger.info('Result saved to: %s', file_path)
        return 0

    except Exception:
        logger.exception('Collection job failed')
        return 1


if __name__ == '__main__':
    sys.exit(main())