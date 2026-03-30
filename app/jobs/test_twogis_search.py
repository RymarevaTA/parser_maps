from __future__ import annotations

from app.config.logging import setup_logging
from app.config.settings import settings
from app.domain.enums import SourceType
from app.domain.models import CollectionTask, Location
from app.exceptions import CaptchaDetectedError
from app.sources.twogis.collector import TwoGisCollector


def main() -> None:
    setup_logging(settings.log_level)

    task = CollectionTask(
        source=SourceType.TWOGIS,
        category='Автосервис',
        location=Location(
            region='Московская область',
            city='Москва',
            district=None,
        ),
        max_items=100,
    )

    collector = TwoGisCollector(settings)

    try:
        items = collector.collect(task)
    except CaptchaDetectedError as exc:
        print(f'2GIS остановлен: {exc}')
        return

    print(f'Total items: {len(items)}')
    for item in items:
        print('-' * 80)
        print('URL:', item.url)
        print('NAME:', item.name)
        print('ADDRESS:', item.address)
        print('LAT:', item.lat)
        print('LON:', item.lon)
        print('PHONES:', item.phones)
        print('WEBSITE:', item.website)
        print('OPENING STATUS:', item.opening_status)
        print('OPENING HOURS:', item.opening_hours)
        print('RATING:', item.rating)
        print('RATINGS COUNT:', item.ratings_count)
        print('REVIEWS COUNT:', item.reviews_count)


if __name__ == '__main__':
    main()