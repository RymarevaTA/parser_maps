from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import TypeVar


T = TypeVar('T')


def sleep_with_jitter(min_seconds: float, max_seconds: float) -> None:
    time.sleep(random.uniform(min_seconds, max_seconds))


def retry_call(
    func: Callable[[], T],
    attempts: int,
    min_seconds: float,
    max_seconds: float,
) -> T:
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as exc:
            last_error = exc
            if attempt == attempts:
                break
            sleep_with_jitter(min_seconds, max_seconds)

    assert last_error is not None
    raise last_error