"""Словарь ЛР6: наименования объектов и числовые значения признака; выборка по ограничению."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .terms import LinguisticVariable, Term

TOP_K = 3


@dataclass(frozen=True)
class Entry:
    """Строка словаря: объект и значение его признака."""

    id: str
    name: str
    value: float


@dataclass(frozen=True)
class Hit:
    """Объект выборки со степенью соответствия ограничению."""

    entry: Entry
    degree: float


class Dictionary:
    """Объекты предметной области с числовым признаком (сахар, г/л)."""

    def __init__(self, entries: tuple[Entry, ...], lingvar: LinguisticVariable) -> None:
        self._entries, self._lv = entries, lingvar

    @classmethod
    def load(cls, path: Path, lingvar: LinguisticVariable) -> Dictionary:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        field = data["feature"]["field"]
        entries = tuple(Entry(o["id"], o["name"], float(o[field])) for o in data["objects"])
        return cls(entries, lingvar)

    def entry(self, object_id: str) -> Optional[Entry]:
        return next((e for e in self._entries if e.id == object_id), None)

    def by_terms(self, terms: tuple[Term, ...]) -> list[Hit]:
        """Выборка терма или объединения термов («или»); ранжирование по max µ."""
        inside = lambda e: any(t.covers(e.value) for t in terms)
        hits = [Hit(e, max(t.degree(e.value) for t in terms)) for e in self._entries if inside(e)]
        return sorted(hits, key=lambda h: (-h.degree, h.entry.value))

    def by_range(self, low: Optional[float], high: Optional[float]) -> list[Hit]:
        """Выборка числового ограничения; ранжирование по значению признака."""
        inside = lambda e: (low is None or e.value >= low) and (high is None or e.value <= high)
        return sorted((Hit(e, 1.0) for e in self._entries if inside(e)), key=lambda h: h.entry.value)

    def top(self, k: int = TOP_K) -> list[Hit]:
        """k объектов с наибольшим значением признака."""
        return [Hit(e, 1.0) for e in sorted(self._entries, key=lambda e: -e.value)[:k]]

    def term_of(self, object_id: str) -> tuple[Entry, Term] | None:
        entry = self.entry(object_id)
        return (entry, self._lv.of_value(entry.value)) if entry else None
