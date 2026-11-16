"""Текст ответа: выборка по терму/диапазону, топ, значение объекта или вежливый отказ."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .engine import Dictionary, Hit
from .parser import Query

APOLOGY = "Извините,"
REASONS = {
    "price": ("в словаре нет цен и сведений о магазинах", "могу подобрать ликёр по сладости"),
    "worth": ("я не оцениваю вкусы и целесообразность", "могу подобрать ликёр по сладости"),
    "health": ("я не даю советов о дозах алкоголя и здоровье", "с такими вопросами лучше к врачу"),
    "foreign": ("я отвечаю только на вопросы о ликёрах", "спросите, например, про сладость ликёров"),
    "compare": ("сравнение двух объектов — другой класс вопросов", "могу назвать сладость каждого по отдельности"),
    "feature": ("в словаре хранится только признак «сладость»", "спросите про сладость ликёров"),
    "conflict": ("в вопросе два разных терма сладости", "уточните один терм"),
    "unknown": ("вопрос не распознан или не про сладость ликёров", "например: «найди умеренно сладкие ликёры»"),
}


@dataclass(frozen=True)
class Reply:
    """Ответ системы: текст и разобранный запрос с выборкой."""

    text: str
    query: Query
    hits: tuple[Hit, ...] = ()


def answer(query: Query, dictionary: Dictionary) -> Reply:
    """Диспетчер по виду запроса → текст ответа и выборка словаря."""
    handler: dict[str, Callable[[Query, Dictionary], Reply]] = {
        "term": _term, "range": _range, "top": _top, "lookup": _lookup, "refuse": _refuse,
    }
    return handler[query.kind](query, dictionary)


def _term(query: Query, dic: Dictionary) -> Reply:
    terms = query.terms or (query.term,)
    hits = tuple(dic.by_terms(terms))
    head = " или ".join(f"«{t.label}» ({t.low:g}–{t.high:g} г/л)" for t in terms)
    empty = f"В словаре нет ликёров со сладостью {head}."
    return Reply(_listing(hits, f"Ликёры со сладостью {head}", empty), query, hits)


def _range(query: Query, dic: Dictionary) -> Reply:
    hits = tuple(dic.by_range(query.low, query.high))
    head = f"{query.low:g}–{query.high:g}" if query.low is not None and query.high is not None else (f"от {query.low:g}" if query.low is not None else f"до {query.high:g}")
    return Reply(_listing(hits, f"Ликёры с сахаром {head} г/л", f"В словаре нет ликёров с сахаром {head} г/л."), query, hits)


def _top(query: Query, dic: Dictionary) -> Reply:
    hits = tuple(dic.top())
    return Reply(_listing(hits, "Самые сладкие ликёры", ""), query, hits)


def _lookup(query: Query, dic: Dictionary) -> Reply:
    found = dic.term_of(query.object_id)
    if not found:
        return Reply(f"{APOLOGY} такого ликёра в словаре нет.", query)
    entry, term = found
    return Reply(f"{entry.name}: сахар {entry.value:g} г/л — «{term.label}».", query)


def _refuse(query: Query, dic: Dictionary) -> Reply:
    reason, offer = REASONS[query.reason]
    return Reply(f"{APOLOGY} {reason}. {offer.capitalize()}.", query)


def _listing(hits: tuple[Hit, ...], header: str, empty: str) -> str:
    """Список выборки «название — значение» или сообщение о пустой выборке."""
    lines = [f"  {h.entry.name} — {h.entry.value:g} г/л" for h in hits]
    return f"{header}:\n" + "\n".join(lines) if hits else empty
