from __future__ import annotations

from app.config.logging import setup_logging
from app.config.settings import settings
from app.domain.enums import SourceType
from app.domain.models import CollectionTask, Location
from app.sources.yandex.collector import YandexCollector


def main() -> None:
    setup_logging(settings.log_level)

    task = CollectionTask(
        source=SourceType.YANDEX,
        category='Автосервис',
        location=Location(
            region='Московская область',
            city='Москва',
            district=None,
        ),
        max_items=2,
    )

    collector = YandexCollector(settings)
    items = collector.collect(task)

    print(f'Total items: {len(items)}')
    for item in items[:10]:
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
        print('LEGAL NAME:', item.legal_name)
        print('INN:', item.inn)


if __name__ == '__main__':
    main()