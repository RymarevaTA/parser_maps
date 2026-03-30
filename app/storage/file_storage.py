from __future__ import annotations

import json
from pathlib import Path

from app.domain.models import CollectionResult


class FileStorage:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save_result(self, result: CollectionResult) -> Path:
        source = result.task.source.value
        category = result.task.category.replace(' ', '_').lower()
        city = (result.task.location.city or 'unknown_city').replace(' ', '_').lower()

        file_path = self.output_dir / f'{source}_{category}_{city}.json'

        with file_path.open('w', encoding='utf-8') as f:
            json.dump(result.model_dump(mode='json'), f, ensure_ascii=False, indent=2)

        return file_path