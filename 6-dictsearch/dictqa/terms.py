"""Лингвистическая переменная признака: термы, их µ-функции и диапазоны из анкет."""
from __future__ import annotations

import json
import re
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Pattern, Sequence


def _interp(mu: Sequence[tuple[float, float]], x: float) -> float:
    """Кусочно-линейная функция принадлежности по точкам анкетной сетки."""
    xs = [p[0] for p in mu]
    i = max(0, min(len(mu) - 2, bisect_right(xs, x) - 1))
    (x0, y0), (x1, y1) = mu[i], mu[i + 1]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0) if x1 != x0 else y0


@dataclass(frozen=True)
class Term:
    """Терм: ключ, название, диапазон значений и точки µ-функции."""

    key: str
    label: str
    low: float
    high: float
    mu: tuple[tuple[float, float], ...]

    def degree(self, x: float) -> float:
        """µ(x) на всей шкале признака (за краями сетки — значение крайней точки)."""
        return _interp(self.mu, min(max(x, self.mu[0][0]), self.mu[-1][0]))

    def covers(self, x: float) -> bool:
        """Входит ли значение в чёткий диапазон терма [low, high)."""
        return self.low <= x < self.high


class LinguisticVariable:
    """Семейство термов признака; находит термы в тексте, поглощая длинные образы первыми."""

    def __init__(self, terms: tuple[Term, ...], unit: str, patterns: Sequence[tuple[Term, str]]) -> None:
        self.terms, self.unit = terms, unit
        ordered = sorted(patterns, key=lambda tp: -len(tp[1]))
        alts = [f"(?P<g{i}>(?<![\\w-])(?:{p}))" for i, (_, p) in enumerate(ordered)]
        self._pattern = re.compile("|".join(alts))
        self._owners = {f"g{i}": term for i, (term, _) in enumerate(ordered)}

    @classmethod
    def load(cls, terms_path: Path, lexicon_path: Path) -> LinguisticVariable:
        data = json.loads(Path(terms_path).read_text(encoding="utf-8"))
        table = json.loads(Path(lexicon_path).read_text(encoding="utf-8"))["term_patterns"]
        terms = tuple(_term(t) for t in data["terms"])
        return cls(terms, data["unit"], [(t, p) for t in terms for p in table[t.key]])

    def term(self, key: str) -> Term:
        return next(t for t in self.terms if t.key == key)

    def of_value(self, x: float) -> Term:
        """Терм значения признака: max по µ."""
        return max(self.terms, key=lambda t: t.degree(x))

    def matches(self, text: str) -> list[Term]:
        """Разные термы в тексте в порядке их появления; «не очень» бьёт «очень» и «не»."""
        return list(dict.fromkeys(self._owners[m.lastgroup] for m in self._pattern.finditer(text)))


def _term(spec: Mapping) -> Term:
    mu = tuple((float(x), float(m)) for x, m in spec["mu"])
    return Term(spec["key"], spec["label"], spec["low"], spec["high"], mu)
