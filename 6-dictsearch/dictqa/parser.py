"""Разбор вопроса за три шага (по конспекту ЛР6): объект → признак → терм/ограничение.

Омонимы разрешаются контекстом ещё до шага тематики:
  «сколько стоит», «почём» → цена (отказ); «стоит ли» → оценка целесообразности;
  «не» и «очень» — части образов термов («не очень сладкий»), не отдельные слова;
  «слаще 300» → порог ge, «что слаще: A или B» → сравнение (другой класс вопросов).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Pattern

from dialogue.lexicon import Lexicon  # алиасы ликёров ЛР5 (bootstrap.py)

from .markers import Markers
from .terms import LinguisticVariable, Term
from .text import normalize

NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
INTERVAL = re.compile(r"от (\d+(?:[.,]\d+)?) до (\d+(?:[.,]\d+)?)|(?<![\w-])(\d+(?:[.,]\d+)?)-(\d+(?:[.,]\d+)?)(?![\w-])")
QE_TOL, QE_MIN = 0.1, 25.0  # «около N» → ±max(25, 0.1·N) г/л
OR_WORD = re.compile(r"(?<![\w-])(или|либо)(?![\w-])")
REFUSAL_ORDER = ("price", "health", "worth", "foreign")


@dataclass(frozen=True)
class Query:
    """Результат разбора: вид запроса и параметры ограничения на признак."""

    kind: str  # term | range | top | lookup | refuse
    term: Optional[Term] = None
    terms: tuple[Term, ...] = ()
    low: Optional[float] = None
    high: Optional[float] = None
    object_id: Optional[str] = None
    reason: str = ""


class Parser:
    """Маркеры + лингвистическая переменная + лексикон названий ликёров → Query."""

    def __init__(self, markers: Markers, lingvar: LinguisticVariable, lexicon: Lexicon) -> None:
        self._m, self._lv, self._lex = markers, lingvar, lexicon
        self._ops: Pattern[str] = markers.union("ge", "le", "qe")

    def parse(self, raw: str) -> Query:
        text = normalize(raw)
        return self._refusal(text) or self._constraint(text)

    # --- шаг 0: омонимы и отказы ---

    def _refusal(self, text: str) -> Optional[Query]:
        kind = next((k for k in REFUSAL_ORDER if self._m.hits(k, text)), None)
        return Query("refuse", reason=kind) if kind else self._compare(text)

    def _compare(self, text: str) -> Optional[Query]:
        """«Что слаще: A или B» — сравнительная форма и два объекта словаря."""
        many = len(self._liqueur_ids(text)) >= 2
        return Query("refuse", reason="compare") if many and self._m.hits("compare", text) else None

    # --- шаг 1: тематика (объект), шаг 2: признак ---

    def _constraint(self, text: str) -> Query:
        if not self._on_topic(text):
            return Query("refuse", reason="unknown")
        if self._m.hits("other_feature", text) and not self._m.hits("feature_sugar", text):
            return Query("refuse", reason="feature")
        return self._parse_known(text)

    def _on_topic(self, text: str) -> bool:
        topic = self._m.hits("object", text) or self._m.hits("feature_sugar", text)
        return bool(topic or self._liqueur_ids(text))

    def _parse_known(self, text: str) -> Query:
        for probe in (self._top, self._numeric, self._lookup, self._term):
            found = probe(text)
            if found:
                return found
        return Query("refuse", reason="unknown")

    # --- шаг 3: ограничение ---

    def _top(self, text: str) -> Optional[Query]:
        return Query("top") if self._m.hits("top", text) else None

    def _numeric(self, text: str) -> Optional[Query]:
        return self._interval(text) or self._threshold(text)

    def _interval(self, text: str) -> Optional[Query]:
        m = INTERVAL.search(text)
        nums = [g for g in m.groups() if g] if m else []
        return Query("range", low=float(nums[0]), high=float(nums[1])) if len(nums) == 2 else None

    def _threshold(self, text: str) -> Optional[Query]:
        op = self._ops.search(text)
        num = NUMBER.search(text, op.end() if op else 0)
        ok = num and (op or self._m.hits("feature_sugar", text))
        return self._range(op, num) if ok else None

    def _range(self, op: Optional[re.Match], num: re.Match) -> Query:
        low, high = self._bounds(op.group(0) if op else "", float(num.group(0).replace(",", ".")))
        return Query("range", low=low, high=high)

    def _bounds(self, phrase: str, v: float) -> tuple[Optional[float], Optional[float]]:
        direction = next((k for k in ("ge", "le", "qe") if self._m.full(k, phrase)), "qe")
        return {"ge": (v, None), "le": (None, v)}.get(direction, (v - self._tol(v), v + self._tol(v)))

    @staticmethod
    def _tol(v: float) -> float:
        return max(QE_MIN, QE_TOL * v)

    def _lookup(self, text: str) -> Optional[Query]:
        ids = self._liqueur_ids(text)
        found = len(ids) == 1 and self._m.hits("feature_sugar", text)
        return Query("lookup", object_id=ids[0]) if found else None

    def _term(self, text: str) -> Optional[Query]:
        """Терм(ы): «сладкий или сухой» — объединение; «сладкий без сахара» — конфликт."""
        terms = self._lv.matches(text)
        if len(terms) > 1 and not OR_WORD.search(text):
            return Query("refuse", reason="conflict")
        return Query("term", term=terms[0], terms=tuple(terms)) if terms else None

    def _liqueur_ids(self, text: str) -> list[str]:
        return [m.value for m in self._lex.mentions(text) if m.kind == "liqueur"]
