"""Словоформы, исправление опечаток (ЛР8) и привязка упоминаний к каталогу."""
from dataclasses import dataclass
from functools import lru_cache
import re
import unicodedata

from pymorphy3 import MorphAnalyzer
from dialogue.text import plain
from typos.corrector import NameCorrector
from typos.distance import damerau_levenshtein

WORDS = re.compile(r"-?\d+(?:[.,]\d+)?|[^\W_]+(?:-[^\W_]+)*|[%<>≤≥]", re.UNICODE)
MORPH = MorphAnalyzer()
COMMANDS = {"добавить": "добавь", "удалить": "удали", "изменить": "измени", "поменять": "поменяй",
            "поставить": "поставь", "снять": "сними", "убрать": "убери", "исправить": "исправь",
            "создать": "создай", "сохранить": "сохрани", "обновить": "обнови", "записать": "запиши",
            "внести": "внеси", "запомнить": "запомни", "добавлять": "добавь", "удалять": "удали"}


@lru_cache(maxsize=4096)
def command(token):
    return next((COMMANDS[p.normal_form] for p in MORPH.parse(token)
                 if p.tag.mood == "impr" and p.normal_form in COMMANDS), None)


def words(text):
    text = unicodedata.normalize("NFC", text.casefold()).replace("ё", "е").replace("\u0301", "")
    text = re.sub("[‑–—−]", "-", text)
    return WORDS.findall("".join(plain(c) for c in text))


@lru_cache(maxsize=8192)
def lemma(word):
    return MORPH.parse(word)[0].normal_form.replace("ё", "е")


def one_edit(a, b):
    return abs(len(a) - len(b)) <= 1 and damerau_levenshtein(a, b) == 1


class Spelling:
    """Обычные слова вопросов. Допускается одна правка, если кандидат единственный."""

    def __init__(self, phrases):
        self.vocabulary = {token for phrase in phrases for token in words(phrase) if len(token) >= 4}

    @lru_cache(maxsize=4096)
    def correct(self, token):
        if len(token) < 4 or len(token) > 45 or token in self.vocabulary or MORPH.word_is_known(token):
            return token
        choices = [word for word in self.vocabulary if one_edit(word, token)]
        return choices[0] if len(choices) == 1 else token


@dataclass(frozen=True)
class Question:
    raw: str
    text: str
    lemmas: str
    tagged: str
    ids: tuple
    cocktails: tuple
    tastes: tuple
    countries: tuple
    corrections: tuple
    commands: tuple
    doubts: tuple = ()

    def has(self, pattern):
        return any(re.search(pattern, layer) for layer in (self.text, self.lemmas, " ".join(self.commands)))


def alias_pattern(alias, kind):
    term = re.escape(" ".join(words(alias)))
    suffix = r"[а-я]*" if kind in ("taste", "country") else r"(?:а|я|у|ю|е|ы|и|ом|ем|ой|ою|ку|ка)?"
    return rf"(?<![\w-]){term}{suffix}(?![\w-])"


def entries(table):
    rows = [(a, kind, key) for kind, values in table.items() for key, aliases in values.items() for a in aliases]
    return [(re.compile(alias_pattern(a, k)), k, v) for a, k, v in sorted(rows, key=lambda row: -len(row[0]))]


def nonoverlap(matches):
    chosen = []
    for start, end, key in sorted(matches, key=lambda m: (m[0], -m[1])):
        if not chosen or start >= chosen[-1][1]:
            chosen.append((start, end, key))
    return chosen


def name_table(table):
    names = {key: [" ".join(words(a)) for a in aliases] for key, aliases in table["liqueur"].items()}
    return names | {f"c:{key}": [" ".join(words(a)) for a in aliases] for key, aliases in table["cocktail"].items()}


class Language:
    def __init__(self, table, spelling):
        self.patterns = entries(table)
        self.brands = {a: key for key, aliases in table["liqueur"].items() for a in aliases if a.isalpha()}
        self.spelling, self.names = spelling, NameCorrector(name_table(table))

    def mentions(self, text, kind):
        found = [(m.start(), m.end(), key) for pattern, k, key in self.patterns if k == kind for m in pattern.finditer(text)]
        if kind == "liqueur":
            found.extend(self.inflected(text))
        return nonoverlap(found)

    def bare_cocktail(self, q):
        return bool(q.cocktails and self.mentions(q.text, "cocktail") == [(0, len(q.text), q.cocktails[0])])

    def inflected(self, text):
        for m in re.finditer(r"[а-я]+", text):
            key = self.brands.get(lemma(m[0]))
            if key:
                yield m.start(), m.end(), key

    @lru_cache(maxsize=4096)
    def recognized_name(self, token):
        return any(p.fullmatch(token) for p, kind, _ in self.patterns if kind in ("liqueur", "cocktail"))

    def parse(self, raw):
        original = words(raw)
        named, doubts = self.restore_names(original)
        tokens = [t if self.recognized_name(t) else self.spelling.correct(t) for t in named]
        changes = tuple((a, b) for a, b in zip(original, tokens) if a != b)
        return self.analyze(raw, tokens, changes, doubts)

    def restore_names(self, original):
        """ЛР8. Искажённое название заменяется ближайшим по Дамерау — Левенштейну."""
        tokens, doubts = list(original), []
        for match in self.names.scan(tokens, lambda i: self.familiar(tokens[i])):
            self.apply(match, tokens, doubts)
        return tokens, tuple(doubts)

    def apply(self, match, tokens, doubts):
        if match.ambiguous:
            return doubts.append(tuple(dict.fromkeys(c.key for c in match.candidates)))
        tokens[match.start:match.end] = match.candidates[0].alias.split()

    @lru_cache(maxsize=4096)
    def familiar(self, token):
        return self.recognized_name(token) or token in self.spelling.vocabulary or MORPH.word_is_known(token)

    def analyze(self, raw, tokens, changes, doubts=()):
        text = " ".join(tokens)
        found = [self.mentions(text, kind) for kind in ("liqueur", "cocktail", "taste", "country")]
        tagged = substitute(text, found[0])
        slots = [tuple(dict.fromkeys(key for _, _, key in group)) for group in found]
        return Question(raw, text, " ".join(map(lemma, tokens)), tagged, *slots, changes, tuple(filter(None, map(command, tokens))), doubts)


def substitute(text, mentions):
    for start, end, key in reversed(mentions):
        text = text[:start] + key + text[end:]
    return text
