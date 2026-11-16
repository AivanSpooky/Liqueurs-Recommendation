"""Общие объекты тестов ЛР6."""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import bootstrap  # noqa: F401, E402

from dictqa.service import DictQA  # noqa: E402


@lru_cache(maxsize=1)
def qa() -> DictQA:
    return DictQA.load(ROOT)
