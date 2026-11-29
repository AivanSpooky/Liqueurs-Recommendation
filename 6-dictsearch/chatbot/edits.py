"""Команды записи. Все проверки выполняются до изменения состояния сессии."""
from dataclasses import replace
import re
from recsys.domain.model import Liqueur, SugarClass
from .answers import Clarify, Unavailable, selected, recipe, value
from .intent import RATING, EDIT

CARD = ("Для новой карточки введите через ; восемь полей: страна; производитель; крепость %; сахар г/л; "
        "объём л; горечь да/нет; дерево да/нет; название ликёра с таким же вкусом. Для выхода — /отмена.")
GROUP = r"групп|ветк|таксоном|категори|классификац"
DELETE = r"удали|убери|исключи|сотри|удалить"
NUMBER = r"-?\d+(?:[.,]\d+)?"
NEW_NAME = r"([\wÀ-žА-Яа-яЁё][\wÀ-žА-Яа-яЁё '’-]{0,70}?)"


def edit(q, s):
    if q.has(r"\bне (?:\w+ ){0,1}(?:удал|добав|меня|став|постав|измен)|\bесли\b") or max(len(q.commands), len(re.findall(EDIT, q.text))) > 1:
        raise Unavailable("Для правки нужна одна прямая команда. Пример: «измени крепость Калуа на 20 %».")
    if q.has(RATING):
        return rate(q, s)
    return edit_object(q, s)


def rate(q, s):
    d, = selected(q, s)
    if q.has(DELETE + "|сними"):
        s.ratings.pop(d.id, None)
        return f"{d.name}: отметка снята."
    return set_rating(d, "дизлайк" if q.has("дизлайк") else "лайк", s)


def set_rating(d, rating, s):
    s.ratings[d.id] = rating
    return f"{d.name}: поставлен {rating}."


def edit_object(q, s):
    if q.has(GROUP):
        return add_group(q, s)
    if q.has(r"коктейл|рецепт") or q.cocktails:
        return add_recipe(q, s)
    return edit_drink(q, s)


def proposed_name(raw, pattern):
    quoted = re.search(r'[«“"]([^»”"]+)[»”"]', raw)
    found = quoted or re.search(pattern, raw.strip(" .?!"), re.I)
    if not found:
        raise Clarify("Укажите название в кавычках «…».")
    return found[1].strip()


def add_group(q, s):
    if q.has(DELETE):
        raise Unavailable("Поддерживается добавление вкусовой группы. Удаление ветки не предусмотрено.")
    name = proposed_name(q.raw, r"(?:группу|категорию|ветку)(?: вкуса)?\s+" + NEW_NAME + "$")
    existing = s.groups | {v for d in s.drinks.values() for v in d.taste.levels}
    return store_group(s, name, existing)


def store_group(s, name, existing):
    if name.casefold() in {v.casefold() for v in existing}:
        return f"Группа «{name}» уже есть."
    s.groups.add(name)
    s.invalidate()
    return f"Добавлена вкусовая группа «{name}»."


def add_recipe(q, s):
    if q.has(DELETE):
        raise Unavailable("Поддерживается добавление рецепта. Для удаления коктейля команды нет.")
    if q.cocktails:
        return "Такой коктейль уже есть. " + recipe(q, s)
    return new_recipe(q, s)


def new_recipe(q, s):
    title, sep, rest = q.raw.partition(":")
    name = proposed_name(title, r"(?:коктейль|рецепт)\s+" + NEW_NAME + "$")
    if not sep:
        raise Clarify("Укажите ингредиенты после двоеточия. Например, «добавь коктейль Вечер: Baileys, кофе».")
    return save_recipe(s, name, rest)


def save_recipe(s, name, rest):
    parts = [p.strip(" .") for p in re.split(r",|\s+и\s+", rest, flags=re.I) if p.strip(" .")]
    ids, other = [], []
    for part in parts:
        ingredient(part, s, ids, other)
    return insert_recipe(s, name, ids, other)


def ingredient(part, s, ids, other):
    q = s.language.parse(part)
    if q.ids and all(i in s.drinks for i in q.ids):
        ids.extend(q.ids)
    else:
        other.append(part)


def insert_recipe(s, name, ids, other):
    if not ids:
        raise Clarify("В рецепте нужен хотя бы один известный ликёр.")
    s.recipes[name.casefold()] = dict(name=name, liqueurs=list(dict.fromkeys(ids)), other=other)
    s.invalidate()
    return f"Добавлен коктейль «{name}»."


def edit_drink(q, s):
    if q.has(DELETE):
        return remove(selected(q, s)[0], s)
    if q.has(r"добав|внеси|запиши|новый ликер"):
        return begin_card(q, s)
    return change(selected(q, s)[0], q, s)


def remove(d, s):
    if len(s.drinks) == 1:
        raise Unavailable("Для поиска нужен хотя бы один ликёр в каталоге.")
    affected = [key for key, r in s.recipes.items() if d.id in r["liqueurs"]]
    drop(s, d.id, affected)
    return f"Из каталога беседы удалён {d.name}. Снято связанных рецептов: {len(affected)}."


def drop(s, key, affected):
    del s.drinks[key]
    s.ratings.pop(key, None)
    for recipe_id in affected:
        del s.recipes[recipe_id]
    s.invalidate()


def begin_card(q, s):
    if any(i in s.drinks for i in q.ids):
        return "Этот ликёр уже есть в каталоге."
    leader = r"лик[её]р" if re.search(r"\bлик[её]р\s", q.raw, re.I) else r"(?:внеси|запиши|добавь)"
    pattern = leader + r"\s+" + NEW_NAME + r"(?:\s+в (?:базу|список лик[её]ров|каталог))?$"
    return request_card(proposed_name(q.raw, pattern), s)


def request_card(name, s):
    s.pending = ("card", name)
    return f"Новая карточка «{name}». " + CARD


def num(raw, low, high):
    if not re.fullmatch(NUMBER, raw):
        raise Clarify("Введите число, используя точку или запятую.")
    return checked_range(float(raw.replace(",", ".")), low, high)


def checked_range(v, low, high):
    if not low <= v <= high:
        raise Clarify(f"Значение должно быть в пределах {low:g}–{high:g}.")
    return v


def flag(raw):
    if raw.casefold() not in ("да", "нет"):
        raise Clarify("Для двух признаков нужны значения «да» или «нет».")
    return raw.casefold() == "да"


def fill_card(s, name, raw):
    parts = [p.strip() for p in raw.split(";")]
    if len(parts) != 8 or not all(parts):
        raise Clarify(CARD)
    taste_from, = selected(s.language.parse(parts[-1]), s)
    return commit_card(s, name, parts, taste_from.taste)


def commit_card(s, name, p, taste):
    key = f"L{s.next_id:02d}"
    abv, sugar, vol = num(p[2], 0, 100), num(p[3], 0, 1000), num(p[4], .05, 5)
    cls = next(c for limit, c in zip((200, 250, 350, 1001), SugarClass) if sugar < limit)
    d = Liqueur(key, name, p[1], p[0], flag(p[5]), flag(p[6]), abv, sugar, vol, taste, cls)
    return insert_drink(s, d)


def insert_drink(s, d):
    s.drinks[d.id] = d
    s.next_id += 1
    s.pending = None
    s.invalidate()
    return f"В каталог добавлен {d.name} ({d.id})."


def change(d, q, s):
    if q.has(r"дерев|бочк|выдерж"):
        return save(s, replace(d, wood_contact=not q.has(r"\bне\b|\bбез\b")), "контакт с деревом")
    if q.has(r"стран"):
        return change_country(d, q, s)
    return change_abv(d, q, s)


def change_country(d, q, s):
    target = re.search(r"\bна\s+([а-яёА-ЯЁ -]+)[.!?]?\s*$", q.raw, re.I)
    if not target:
        raise Clarify("Укажите новую страну после слова «на».")
    return save(s, replace(d, country=target[1].strip()), "страна")


def change_abv(d, q, s):
    numbers = re.findall(NUMBER, q.tagged.replace(d.id, ""))
    if not q.has(r"крепост|градус|%") or len(numbers) != 1:
        raise Clarify("Укажите изменяемый признак и значение. Например, «измени крепость Калуа на 20 %».")
    return save(s, replace(d, abv=num(numbers[0], 0, 100)), "крепость")


def save(s, d, label):
    s.drinks[d.id] = d
    s.invalidate()
    key = {"крепость": "abv", "страна": "country", "контакт с деревом": "wood_contact"}[label]
    return f"{d.name}: обновлено поле «{label}», значение — {value(d, key)}."
