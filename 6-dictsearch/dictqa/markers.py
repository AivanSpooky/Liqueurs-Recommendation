"""Маркеры вопроса: опорные слова объекта, признака, операторов и причин отказа."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Mapping, Pattern, Sequence


def _alt(items: Sequence[str]) -> Pattern[str]:
    """Альтернатива маркеров: длинные первыми, каждый — с начала слова."""
    ordered = sorted(items, key=len, reverse=True)
    return re.compile("|".join(rf"(?<![\w-])(?:{p})" for p in ordered))


def _flatten(value: object) -> list[str]:
    """Маркер-массив или вложенный словарь массивов → плоский список образов."""
    if isinstance(value, Mapping):
        return [item for sub in value.values() for item in _flatten(sub)]
    return list(value) if isinstance(value, list) else []


class Markers:
    """Regex-альтернативы по видам маркеров из lexicon.json."""

    def __init__(self, table: Mapping[str, Sequence[str]]) -> None:
        self._items = {k: tuple(v) for k, v in table.items()}
        self._pats = {k: _alt(v) for k, v in table.items() if v}

    @classmethod
    def load(cls, path: Path) -> Markers:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls({k: _flatten(v) for k, v in raw.items()})

    def items(self, kind: str) -> tuple[str, ...]:
        return self._items[kind]

    def hits(self, kind: str, text: str) -> bool:
        return kind in self._pats and self._pats[kind].search(text) is not None

    def match(self, kind: str, text: str) -> re.Match | None:
        return self._pats[kind].search(text) if kind in self._pats else None

    def union(self, *kinds: str) -> Pattern[str]:
        """Общая альтернатива нескольких видов (операторы ge/le/qe — длинные первыми)."""
        return _alt([p for k in kinds for p in self._items[k]])

    def full(self, kind: str, phrase: str) -> bool:
        """Фраза целиком совпадает с одним из образов вида (для операторов ge/le/qe)."""
        return any(re.fullmatch(p, phrase) for p in self._items[kind])
