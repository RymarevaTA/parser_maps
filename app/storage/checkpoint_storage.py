from __future__ import annotations

import json
from pathlib import Path

from app.domain.models import PlaceNormalized


class CheckpointStorage:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def append_items(self, file_name: str, items: list[PlaceNormalized]) -> Path:
        file_path = self.output_dir / file_name

        with file_path.open('a', encoding='utf-8') as f:
            for item in items:
                f.write(json.dumps(item.model_dump(mode='json'), ensure_ascii=False) + '\n')

        return file_path