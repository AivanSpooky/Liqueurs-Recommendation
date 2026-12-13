"""Факты, возможности и сравнение по актуальным данным беседы."""
from dialogue.rules import Utterance

from .intent import BUY, HEALTH, WEATHER

HELP = ("Я могу назвать свойства ликёра и состав коктейля, найти напитки по условиям, "
        "подобрать аналог, сравнить два ликёра и изменить каталог этой беседы.")
PERSONALIZE = ("Да. Назовите понравившийся ликёр, и я подберу похожие по признакам. "
               "Можно также указать, что не понравилось, или задать условия по стране, вкусу и крепости.")
FIELDS = {
    "abv": (r"крепост|крепк|крепок|крепче|градус|алкогол|слабее|спирт", "крепость", "%"),
    "sugar": (r"слад|сахар|слаще", "сахар", "г/л"),
    "volume": (r"объем|литр", "объём", "л"),
    "country": (r"стран|родом", "страна", ""),
    "producer": (r"производител|производит|выпускает", "производитель", ""),
    "wood_contact": (r"выдерж|дерев|бочк", "контакт с деревом", ""),
    "bitter": (r"горче|гореч|горьк", "выраженная горечь", ""),
}
LABELS = {"taste": "вкус", "numeric": "числовые признаки", "binary": "горечь и дерево",
          "sugar_class": "класс сладости", "producer": "производитель", "country": "страна"}


class Clarify(ValueError):
    """Пользователь может заполнить недостающий слот отдельной репликой."""


class Unavailable(ValueError):
    """Недостающие сведения или неподдерживаемый предмет вопроса."""


def selected(q, s, n=1):
    if len(q.ids) < n:
        raise Clarify("Назовите два ликёра для сравнения." if n == 2 else "О каком ликёре из каталога идёт речь?")
    if len(q.ids) != n or any(i not in s.drinks for i in q.ids):
        raise Unavailable("Проверьте названия и число ликёров. Например, можно спросить про Baileys.")
    return [s.drinks[i] for i in q.ids]


def value(d, key):
    v = getattr(d, key)
    if isinstance(v, bool):
        return "да" if v else "нет"
    unit = FIELDS[key][2]
    return f"{v:g} {unit}" if unit else str(v)


def fields(q):
    if q.has(r"где производ|где выпуска"):
        return ["country"]
    return [key for key, (pattern, _, _) in FIELDS.items() if q.has(pattern)]


def fact(q, s):
    d, = selected(q, s)
    if q.has(r"из чего|состав|основ|дела|сделан|на чем"):
        return f"{d.name}. По описанию в каталоге: {d.notes or 'состав не указан.'}"
    keys = fields(q) or ([] if q.has("вкус") else ["country", "abv", "sugar"])
    return describe(d, keys, q)


def describe(d, keys, q):
    items = [f"{FIELDS[k][1]} — {value(d, k)}" for k in keys]
    if q.has(r"вкус|расскажи|что такое|что за ликер|что известно"):
        items.append("вкусовая группа — " + " / ".join(d.taste.levels))
    return f"{d.name}: " + (", ".join(items) or " / ".join(d.taste.levels)) + "."


def recipe(q, s):
    if not q.cocktails:
        raise Clarify("Какой коктейль вас интересует?")
    return ingredients_text(q, s)


def ingredients_text(q, s):
    warning = " Количества и порядок приготовления в базе не записаны." if q.has(r"приготов") else ""
    r = s.recipes[q.cocktails[0]]
    ingredients = [s.names(r["liqueurs"]), *r["other"]]
    return f"{r['name']}. Ингредиенты по базе: " + ", ".join(filter(None, ingredients)) + "." + warning


def taxonomy(q, s):
    targets = q.tastes or (("Кофейные",) if q.has(r"\bкофе\b") else ())
    if targets:
        return group_members(targets, s)
    groups = sorted({d.taste.l1 for d in s.drinks.values()} | s.groups)
    return "Верхний уровень вкусовой классификации: " + ", ".join(groups) + "."


def group_members(targets, s):
    names = s.names(d.id for d in s.drinks.values() if set(targets).intersection(d.taste.levels))
    notes = {"Амаро": "Группа горьких многотравных ликёров.", "Кройтер": "Группа пряно-травяных ликёров."}
    return f"{', '.join(targets)}. {notes.get(targets[0], '')} В каталоге: {names or 'пока нет записей'}."


def abilities(action, q, s):
    if action == "rating":
        d, = selected(q, s)
        mark = s.ratings.get(d.id, "отметки нет")
        return ("Да. " if mark == ("дизлайк" if q.has("дизлайк") else "лайк") else "Нет. ") + f"{d.name}: {mark}."
    return ability_text(action, s)


def counted(n, forms):
    digit = n % 10
    form = 2 if 11 <= n % 100 <= 14 else (0 if digit == 1 else 1 if 2 <= digit <= 4 else 2)
    return f"{n} {forms[form]}"


def ability_text(action, s):
    choices = {"size": f"В каталоге беседы {counted(len(s.drinks), ('ликёр', 'ликёра', 'ликёров'))} и {counted(len(s.recipes), ('коктейль', 'коктейля', 'коктейлей'))}.",
               "filters": "В вопросе можно задать страну, вкус, крепость, сахар, сладость и выраженную горечь.",
               "dislikes": "Отмеченные напитки исключаются из выдачи. Сходство с дизлайком снижает оценку кандидата.",
               "buy": "Оформить покупку через меня нельзя. Могу подобрать ликёр по вкусу и крепости."}
    return choices.get(action, PERSONALIZE if action == "personalize" else HELP)


def compare(q, s):
    a, b = selected(q, s, 2)
    if q.cocktails:
        return for_recipe(a, b, s.recipes[q.cocktails[0]])
    pairs = [comparison_field(a, b, k, q) for k in fields(q)]
    return " ".join(pairs) if pairs else similarity(a, b, s)


def comparison_field(a, b, k, q):
    x, y = getattr(a, k), getattr(b, k)
    detail = f"{a.name} — {value(a, k)}, {b.name} — {value(b, k)}."
    if x == y or k in ("country", "producer", "wood_contact", "bitter"):
        return f"{FIELDS[k][1].capitalize()}: {detail}" + (" Значения совпадают." if x == y else "")
    return numeric_comparison(k, a, b, q, detail)


def numeric_comparison(k, a, b, q, detail):
    low = q.has(r"слабее|меньше|менее|ниже")
    winner = (min if low else max)((a, b), key=lambda d: getattr(d, k))
    return f"{FIELDS[k][1].capitalize()} {'ниже' if low else 'выше'} у {winner.name}. {detail}"


def similarity(a, b, s):
    matrix = s.recsys.recommender.matrix
    parts = matrix.measure.contributions(a, b)
    best = max(parts, key=parts.get)
    return (f"{a.name} и {b.name}: сходство {matrix.get(a.id, b.id):.3f} из 1. Наибольший вклад: "
            f"{LABELS[best]} ({parts[best]:.3f}). Вкус: {a.taste.l3} и {b.taste.l3}. Сахар: {a.sugar:g} и {b.sugar:g} г/л.")


def for_recipe(a, b, r):
    choices = [d.name for d in (a, b) if d.id in r["liqueurs"]]
    return (f"В записи «{r['name']}» указаны: {', '.join(choices) or 'ни один из этих двух'}. "
            f"Для выбора по сладости: {a.name} — {a.sugar:g} г/л, {b.name} — {b.sugar:g} г/л.")


def refusal_cue(action, q):
    if q.has(HEALTH):
        return "здоровье"
    return "сколько стоит" if action == "shop" else q.text


def refuse(action, q, s):
    cue = refusal_cue(action, q)
    if not q.has(HEALTH + "|" + WEATHER + "|" + BUY) and action != "shop":
        return "Таких сведений в моей базе нет. Могу назвать свойства ликёра, найти рецепт или сравнить два напитка."
    return s.refusals.answer(Utterance(cue, ()))
