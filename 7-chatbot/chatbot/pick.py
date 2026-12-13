"""Преобразование слотов в запрос к поиску ЛР4 или ранжированию ЛР3."""
import re

from search.query import QueryParser
from .answers import Clarify, Unavailable, selected

LIMIT = re.compile(r"(не менее|не более|не выше|не ниже|не слабее|не крепче|не меньше|не больше|как минимум|как максимум|крепче|слаще|слабее|более|менее|больше|меньше|выше|ниже|от|до|[<>≤≥])\s*(-?\d+(?:[.,]\d+)?)")
LOWER = {"не менее", "не ниже", "не слабее", "не меньше", "как минимум", "крепче", "слаще", "больше", "более", "выше", "от", ">", "≥"}
STRICT = {"крепче", "слаще", "слабее", "больше", "меньше", "более", "менее", "выше", "ниже", ">", "<"}
NEGATIVE = r"\bне (?:понравил\w*|нрав\w*|люблю)|дизлайк"


def bound(match, text):
    op, number = match.groups()
    suffix = text[match.end():].lstrip()
    features = re.findall(r"сахар|слаще|грамм|крепост|крепче|слабее|градус|%", text[:match.start()] + " " + op)
    key = bound_axis(suffix, features)
    return key, "min" if op in LOWER else "max", float(number.replace(",", ".")), op in STRICT


def bound_axis(suffix, features):
    if re.match(r"(грамм|г\b|градус|%)", suffix):
        return "sugar" if re.match(r"грамм|г\b", suffix) else "abv"
    return "sugar" if features and features[-1] in ("сахар", "слаще", "грамм") else "abv"


def numeric(q):
    limits = [bound(m, q.text) for m in LIMIT.finditer(q.text)]
    if re.search(r"\d", q.text) and not limits:
        raise Clarify("Уточните числовую границу, например «крепче 30 градусов» или «сахар до 250 г/л».")
    return limits


SWEET = r"слад|сахар|притор|сироп|десерт|послаще"


def filters(q, s):
    taste = {d.taste.levels[:i+1] for d in s.drinks.values() for i, v in enumerate(d.taste.levels) if v in q.tastes}
    data = {"countries": list(q.countries), "taste": [list(path) for path in sorted(taste)]}
    return add_flags(q, data)


def sweetness_terms(q, s):
    """ЛР6. Термы сладости из вопроса. Выборка идёт по их диапазонам, полученным по анкете."""
    return s.sweetness.matches(q.text) if q.has(SWEET) and not LIMIT.search(q.text) else []


def sweet_match(drink, terms):
    return not terms or any(t.covers(drink.sugar) for t in terms)


def add_flags(q, data):
    if q.has(r"гореч|горьк"):
        data["bitter"] = "no" if q.has(r"без гореч|не горьк") else "yes"
    return data


def search(q, s):
    data, bounds, terms = filters(q, s), numeric(q), sweetness_terms(q, s)
    data, bounds, terms, note = session_filters(s, data, bounds, terms)
    if not any(data.values()) and not bounds and not terms:
        raise Clarify("Уточните вкус, страну или числовую границу. Например, «травяные крепче 30 градусов».")
    return note + term_note(terms) + listing(search_results(q, s, data, (bounds, terms)))


def session_filters(s, data, bounds, terms):
    """Фильтры, поставленные командами беседы (ЛР7). Условие из вопроса важнее фильтра."""
    if not s.filters:
        return data, bounds, terms, ""
    f, data = s.filters, {k: data.get(k) or s.filters["data"].get(k) for k in s.filters["data"] | data}
    bounds, terms = list(f["bounds"]) + bounds, terms or f["terms"]
    return data, bounds, terms, "С учётом фильтров: " + ", ".join(f.get("desc") or []) + ". "


def term_note(terms):
    ranges = [f"«{t.label}» — от {t.low:g} до {t.high:g} г/л" for t in terms]
    return ("По анкете сладость " + ", ".join(ranges) + ". ") if ranges else ""


def search_results(q, s, data, limits):
    validate_scope(q, s)
    (bounds, terms), query = limits, QueryParser(s.recsys.catalog).parse(folded(data, limits[0]))
    return [d for d in s.drinks.values() if query.matches(d) and strict_match(d, bounds) and taste_match(d, q) and sweet_match(d, terms)]


def folded(data, bounds):
    for key, side, number, strict in bounds:
        fold_bound(data.setdefault(key, {}), side, number)
    return data


def validate_scope(q, s):
    for kind in ("taste", "country"):
        for start, _, _ in s.language.mentions(q.text, kind):
            if re.search(r"\b(?:не|кроме|без|не из)\s+$", q.text[:start]):
                raise Clarify("Укажите желаемую страну или вкус утвердительно. Исключение категорий в этом запросе не поддерживается.")


def taste_match(drink, q):
    if not q.tastes:
        return True
    mode = any if q.has(r"\bили\b|\bлибо\b") else all
    return mode(t in drink.taste.levels for t in q.tastes)


def listing(hits):
    if not hits:
        return "Точных совпадений в каталоге нет."
    return "По заданным условиям: " + ", ".join(f"{d.name} ({d.abv:g} %, {d.sugar:g} г/л)" for d in hits) + "."


def fold_bound(bounds, side, number):
    choose = max if side == "min" else min
    bounds[side] = choose(number, bounds.get(side, number))


def strict_match(drink, bounds):
    return all(getattr(drink, key) != n for key, _, n, strict in bounds if strict)


def sign_in_clause(text, key):
    clauses = re.split(r"\s+(?:но|а)\s+|\s+и\s+(?=не )|(?<=нравится)\s+(?=L\d+)|(?<=понравился)\s+(?=L\d+ нет)", text)
    clause = next((part for part in clauses if key in part), "")
    return "дизлайк" if re.search(NEGATIVE + r"|\bнет\b", clause) else "лайк"


def preferences(q, s):
    clauses = re.split(r"[,;.!?]|\s+(?:а|но)\s+", q.raw, flags=re.I)
    parsed = [s.language.parse(part) for part in clauses if part.strip()]
    return {key: sign_in_clause(cl.tagged, key) for cl in parsed for key in cl.ids}


def profile(q, s):
    if q.has(r"нрав|люблю|понрав"):
        s.ratings.update(preferences(q, s))
    ratings = dict(s.ratings)
    ratings.update({i: "лайк" for i in q.ids if not q.has(r"нрав|люблю|понрав")})
    return ranked(s, ratings, candidate_pool(q, s))


def candidate_pool(q, s):
    if not (q.tastes or q.countries or LIMIT.search(q.text)):
        return None
    hits = search_results(q, s, filters(q, s), (numeric(q), sweetness_terms(q, s)))
    return [d.id for d in hits]


def ranked(s, ratings, pool=None):
    if not ratings:
        raise Clarify("Какой ликёр вам нравится? Назовите образец для подбора.")
    likes = [i for i in ratings if ratings[i] == "лайк"]
    dislikes = [i for i in ratings if ratings[i] == "дизлайк"]
    return ranking_text(s, likes, dislikes, pool)


def ranking_text(s, likes, dislikes, pool):
    payload = dict(mode="v3", likes=likes, dislikes=dislikes, top_n=min(3, len(s.drinks)), pool=pool)
    results = s.recsys.recommend(s.recsys.parse(payload))
    lines = [f"{r.item.name} ({r.score:.3f})" for r in results]
    return f"По профилю (+ {s.names(likes) or 'нет'}, − {s.names(dislikes) or 'нет'}): " + ", ".join(lines) + "."


def mix(q, s):
    d, = selected(q, s)
    mixers = s.mixers.get(d.id, [])
    recipes = [r["name"] for r in s.recipes.values() if d.id in r["liqueurs"]]
    return f"{d.name}. Миксеры: {', '.join(mixers) or 'нет записи'}. Коктейли: {', '.join(recipes) or 'нет записи'}."


def pairing(q, s):
    return "Сочетание с мороженым в базе миксеров не записано. Для кофе могу предложить: " + s.names(i for i, m in s.mixers.items() if "кофе" in m) + "."


def substitute(q, s):
    d, = selected(q, s)
    check_recipe(q, s, d)
    pool = [i for i, other in s.drinks.items() if other.taste.l2 == d.taste.l2]
    return replacement_text(d, s, pool)


def check_recipe(q, s, d):
    if not q.cocktails and q.has(r"\bв\b|\bдля\b|коктейл"):
        raise Unavailable("Название коктейля не найдено в базе рецептов. Можно попросить замену без привязки к рецепту.")
    if q.cocktails and d.id not in s.recipes[q.cocktails[0]]["liqueurs"]:
        raise Unavailable("В рецепте выбранного коктейля этот ликёр не указан.")


def replacement_text(d, s, pool):
    if len(pool) < 2:
        return "В той же вкусовой подгруппе другой замены в каталоге нет."
    return "Замена в той же вкусовой подгруппе. " + ranked(s, {d.id: "лайк"}, pool)


def extreme(q, s):
    key = "sugar" if q.has(r"слад|слаще") else "abv"
    choose = min if q.has(r"слаб|наименее") else max
    pool = [d for d in s.drinks.values() if (not q.countries or d.country in q.countries) and taste_match(d, q)]
    limit = choose((getattr(d, key) for d in pool), default=None)
    return listing(d for d in pool if getattr(d, key) == limit) if pool else "Точных совпадений в каталоге нет."


def try_drink(q, s):
    d, = selected(q, s)
    return f"Если вам нравится такой вкус, ориентируйтесь на профиль {d.name}: {d.taste.l3}, крепость {d.abv:g} %, сахар {d.sugar:g} г/л."


def coffee(s):
    names = s.names(i for i, mixers in s.mixers.items() if "кофе" in mixers)
    return "В базе сочетаний для кофе указаны: " + (names or "подходящих записей нет") + "."
