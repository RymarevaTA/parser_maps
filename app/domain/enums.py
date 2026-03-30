from enum import StrEnum

class SourceType(StrEnum):
    YANDEX = 'yandex'
    TWOGIS = 'twogis'

class LocationType(StrEnum):
    CITY = 'city'
    REGION = 'region'
    DISTRICT = 'district'