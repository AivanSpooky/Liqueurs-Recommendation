"""Генератор искажений: вставка, удаление, замена и перестановка соседних букв."""
import random

CYRILLIC = "абвгдежзийклмнопрстуфхцчшщъыьэюя"
LATIN = "abcdefghijklmnopqrstuvwxyz"
KINDS = ("вставка", "удаление", "замена", "перестановка")


def alphabet(word):
    return CYRILLIC if any(c in CYRILLIC for c in word) else LATIN


def insert(word, rng, at):
    return word[:at] + rng.choice(alphabet(word)) + word[at:]


def delete(word, rng, at):
    return word[:at] + word[at + 1:]


def substitute(word, rng, at):
    return word[:at] + rng.choice(alphabet(word).replace(word[at], "")) + word[at + 1:]


def transpose(word, rng, at):
    at = min(at, len(word) - 2)
    return word[:at] + word[at + 1] + word[at] + word[at + 2:]


EDITS = dict(zip(KINDS, (insert, delete, substitute, transpose)))


def letters(word):
    return [i for i, c in enumerate(word) if c.isalpha()]


def damage(word, kind, rng):
    """Одна правка в случайной позиции. Пробелы в составных названиях не трогаются."""
    at = rng.choice(letters(word)[:-1] if kind == "перестановка" else letters(word))
    changed = EDITS[kind](word, rng, at)
    return changed if " " not in changed or changed.count(" ") == word.count(" ") else word


def variants(word, errors, count, seed):
    """count искажённых вариантов слова, в каждом errors правок случайных видов."""
    rng = random.Random(f"{seed}:{word}:{errors}")
    return [_noisy(word, errors, rng) for _ in range(count)]


def _noisy(word, errors, rng):
    kinds = [rng.choice(KINDS) for _ in range(errors)]
    for kind in kinds:
        word = damage(word, kind, rng)
    return word, kinds
