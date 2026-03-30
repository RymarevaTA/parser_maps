from __future__ import annotations

from abc import ABC, abstractmethod

from app.config.settings import Settings
from app.domain.models import CollectionTask, PlaceNormalized


class BaseSourceCollector(ABC):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    def collect(self, task: CollectionTask) -> list[PlaceNormalized]:
        raise NotImplementedError