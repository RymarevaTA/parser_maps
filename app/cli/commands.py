from __future__ import annotations

import argparse

from app.domain.enums import SourceType
from app.domain.models import CollectionTask, Location


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Maps collector')

    parser.add_argument('--source', required=True, choices=[s.value for s in SourceType])
    parser.add_argument('--category', required=True)
    parser.add_argument('--region', default=None)
    parser.add_argument('--city', default=None)
    parser.add_argument('--district', default=None)
    parser.add_argument('--max-items', type=int, default=50)

    return parser


def parse_task_from_args() -> CollectionTask:
    parser = build_parser()
    args = parser.parse_args()

    return CollectionTask(
        source=SourceType(args.source),
        category=args.category,
        location=Location(
            region=args.region,
            city=args.city,
            district=args.district,
        ),
        max_items=args.max_items,
    )