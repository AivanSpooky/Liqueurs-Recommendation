"""Поиск названия объекта, наиболее близкого к искажённому слову или словосочетанию."""
from dataclasses import dataclass

from .distance import damerau_levenshtein
from .threshold import stepped

ENDINGS = ("ами", "ями", "ого", "ему", "ом", "ем", "ой", "ей", "ою", "ую", "а", "я", "у", "ю", "е", "ы", "и")
MIN_STEM = 3


@dataclass(frozen=True)
class Candidate:
    key: str
    alias: str
    distance: int


@dataclass(frozen=True)
class Match:
    start: int
    end: int
    candidates: tuple

    @property
    def ambiguous(self):
        return len({c.key for c in self.candidates}) > 1


def forms(token):
    """Само слово и его основы без типичных падежных окончаний."""
    stems = {token[:-len(e)] for e in ENDINGS if token.endswith(e) and len(token) - len(e) >= MIN_STEM}
    return {token} | stems


class NameCorrector:
    """Словарь названий. Порог ошибок зависит от длины названия, по умолчанию ступенчатый."""

    def __init__(self, aliases, limit=stepped, distance=damerau_levenshtein):
        self.aliases = sorted({(a, key) for key, values in aliases.items() for a in values if len(a) > 3})
        self.limit, self.distance = limit, distance

    def candidates(self, phrase):
        """Названия с тем же числом слов на минимальном допустимом расстоянии."""
        same = [(a, key) for a, key in self.aliases if a.count(" ") == phrase.count(" ")]
        found = [Candidate(key, alias, self.closest(phrase, alias)) for alias, key in same]
        allowed = [c for c in found if c.distance <= self.limit(len(c.alias.replace(" ", "")))]
        best = min((c.distance for c in allowed), default=None)
        return tuple(sorted((c for c in allowed if c.distance == best), key=lambda c: (c.key, c.alias)))

    def closest(self, phrase, alias):
        return min(self.distance(form, alias) for form in forms(phrase))

    def best(self, phrase):
        found = self.candidates(phrase)
        return found[0].key if found and len({c.key for c in found}) == 1 else None

    def scan(self, tokens, skip):
        """Искажённые названия в списке слов. Окно из одних знакомых слов skip(i) не проверяется."""
        matches, i = [], 0
        while i < len(tokens):
            i = self._step(tokens, i, skip, matches)
        return matches

    def _step(self, tokens, i, skip, matches):
        found = next(filter(None, (self._window(tokens, i, width, skip) for width in (3, 2, 1))), None)
        matches.extend([found] if found else [])
        return found.end if found else i + 1

    def _window(self, tokens, i, width, skip):
        span = range(i, i + width)
        if i + width > len(tokens) or all(skip(k) for k in span) or not all(_wordlike(tokens[k]) for k in span):
            return None
        found = self.candidates(" ".join(tokens[k] for k in span))
        return Match(i, i + width, found) if found else None


def _wordlike(token):
    return token.replace("-", "").isalpha()
