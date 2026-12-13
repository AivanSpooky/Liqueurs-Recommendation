"""Команды записи. Меняются только данные беседы — отметки и фильтры поиска.
Содержимое каталога, рецептов и таксономии доменное и не редактируется."""
import re
from .answers import Clarify, Unavailable, selected
from .intent import RATING, EDIT
from . import pick

DELETE = r"удали|убери|исключи|сотри|удалить|сними|сбрось|очисти"
FILTER = r"фильтр|отбор"
FIELDS = ((r"крепост|градус", "abv"), (r"сахар|сладост", "sugar"), (r"стран", "countries"),
          (r"вкус|групп|категори", "taste"), (r"гореч|горьк", "bitter"))
AXES = {"abv": "крепость", "sugar": "сахар"}
SIDES = {"min": "от", "max": "до"}
BITTER = {"yes": "горькие", "no": "не горькие"}


def edit(q, s):
    guard(q)
    if q.has(RATING):
        return rate(q, s)
    return filter_command(q, s) if q.has(FILTER) else denied(q)


def guard(q):
    if q.has(r"\bне (?:\w+ ){0,1}(?:удал|добав|меня|став|постав|измен)|\bесли\b") or max(len(q.commands), len(re.findall(EDIT, q.text))) > 1:
        raise Unavailable("Для правки нужна одна прямая команда. Пример: «поставь лайк на Егермейстер».")


def rate(q, s):
    d, = selected(q, s)
    if q.has(DELETE):
        s.ratings.pop(d.id, None)
        return f"{d.name}: отметка снята."
    return set_rating(d, "дизлайк" if q.has("дизлайк") else "лайк", s)


def set_rating(d, rating, s):
    s.ratings[d.id] = rating
    return f"{d.name}: поставлен {rating}."


def denied(q):
    """Доменные правки запрещены. Сообщение уточняется по теме команды."""
    what = "Состав таксономии вкусов" if q.has(r"групп|ветк|таксоном|категори|классификац") else (
        "Состав рецептов" if q.has(r"коктейл|рецепт") else "Сведения о ликёрах и состав каталога")
    return (f"{what} менять нельзя. Я могу менять только данные беседы — "
            "отметки лайк и дизлайк, фильтры поиска и историю.")


def filter_command(q, s):
    if q.has(DELETE):
        return clear_filters(q, s)
    return store_filter(s, *parse_filter(q, s))


def parse_filter(q, s):
    data, bounds, terms = pick.filters(q, s), pick.numeric(q), pick.sweetness_terms(q, s)
    if not any(data.values()) and not bounds and not terms:
        raise Clarify("Укажите условие фильтра. Например, «поставь фильтр крепче 40» или «фильтр только травяные».")
    return data, bounds, terms


def store_filter(s, data, bounds, terms):
    f = s.filters or {"data": {}, "bounds": [], "terms": []}
    absorb(f, data, bounds, terms)
    s.filters = f
    return f"Поставлен фильтр: {', '.join(f['desc'])}. Поиск будет смотреть только его. Снять — «убери фильтры»."


def absorb(f, data, bounds, terms):
    f["data"].update({k: v for k, v in data.items() if v})
    f["bounds"] += bounds
    if terms:
        f["terms"] = terms
    f["desc"] = describe(f)


def describe(f):
    """Человекочитаемое описание активных фильтров."""
    parts = list(f["data"].get("countries", ()))
    parts += [path[-1] for path in f["data"].get("taste", ())]
    parts += ([BITTER[f["data"]["bitter"]]] if f["data"].get("bitter") else [])
    parts += [f"{AXES[k]} {SIDES[side]} {n:g}" for k, side, n, _ in f["bounds"]]
    return parts + [t.label for t in f["terms"]]


def clear_filters(q, s):
    f = s.filters
    if not f or not (f["data"] or f["bounds"] or f["terms"]):
        return "Активных фильтров нет."
    key = next((k for pattern, k in FIELDS if q.has(pattern)), None)
    return drop_field(f, key, s) if key else reset_filters(s)


def reset_filters(s):
    s.filters = None
    return "Фильтры сняты. Поиск снова смотрит весь каталог."


def drop_field(f, key, s):
    f["bounds"] = [b for b in f["bounds"] if b[0] != key]
    f["data"].pop(key, None)
    if key == "sugar":
        f["terms"] = []
    return reset_filters(s) if not (f["data"] or f["bounds"] or f["terms"]) else kept(f, key, s)


def kept(f, key, s):
    f["desc"] = describe(f)
    s.filters = f
    names = {"abv": "крепости", "sugar": "сахара и сладости", "countries": "стране", "taste": "вкусу", "bitter": "горечи"}
    return f"Снят фильтр по {names[key]}. Остались: {', '.join(f['desc'])}."
