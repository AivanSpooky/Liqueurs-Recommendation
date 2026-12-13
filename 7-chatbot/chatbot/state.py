"""Общая исходная база и независимые изменяемые данные одного диалога."""
from copy import deepcopy
from functools import cached_property, lru_cache
import json

from recsys.domain.catalog import Catalog, JsonCatalogLoader
from recsys.service import DEFAULT_DATASET, RecommendationService
from dialogue.classifier import KeywordClassifier
from dialogue.corpus import Corpus
from dialogue.refusal import RefusalTemplates
from dictqa.terms import LinguisticVariable

from .language import Language, Spelling


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def resources(root):
    data = root.parent / "5-dialogue" / "data"
    lex = read(data / "lexicon.json")
    model = KeywordClassifier.load(data / "keywords.json", data / "lexicon.json")
    forms = [s.text for s in Corpus.load(data / "questions.json").samples()]
    return lex, read(data / "cocktails.json"), model, RefusalTemplates.load(data / "refusals.json"), forms, sweetness(root)


def sweetness(root):
    """ЛР6. Лингвистическая переменная «сладость» с границами термов по анкете."""
    data = root.parent / "6-dictsearch" / "data"
    return LinguisticVariable.load(data / "terms.json", data / "lexicon.json")


class Session:
    def __init__(self, root):
        self.lex, recipes, self.model, self.refusals, self.forms, self.sweetness = resources(root)
        self.drinks = {d.id: d for d in JsonCatalogLoader(DEFAULT_DATASET).load()}
        self.recipes = {r["key"]: deepcopy(r) for r in recipes["cocktails"]}
        self.mixers, self.groups, self.ratings, self.filters = recipes["mixers"], set(), {}, None
        self.pending, self.last, self.last_fields = None, (), ()

    @cached_property
    def recsys(self):
        return RecommendationService(Catalog(self.drinks.values()))

    def invalidate(self):
        self.__dict__.pop("recsys", None)
        self.__dict__.pop("language", None)

    @cached_property
    def language(self):
        table = session_aliases(self.lex, self.recipes)
        table["liqueur"] = {k: v for k, v in table["liqueur"].items() if k in self.drinks}
        self.extend(table)
        return make_language(table, self.forms)

    def extend(self, table):
        for d in self.drinks.values():
            table["liqueur"].setdefault(d.id, []).extend([d.name, d.id])
            table["country"].setdefault(d.country, []).append(d.country)
        for kind, pairs in self.additional_aliases():
            append_aliases(table[kind], pairs)

    def additional_aliases(self):
        tastes = self.groups | {v for d in self.drinks.values() for v in d.taste.levels}
        return [("taste", ((v, v) for v in tastes)), ("cocktail", ((k, r["name"]) for k, r in self.recipes.items()))]

    def names(self, ids):
        return ", ".join(self.drinks[i].name for i in ids if i in self.drinks)


EXTRA = {"Кокосовые": ["кокос"], "Фундучные": ["фундук"], "Кофейные": ["кофейн"]}


def session_aliases(lex, recipes):
    table = {k: deepcopy(lex[k]) for k in ("liqueur", "cocktail", "taste", "country")}
    table["cocktail"] = {k: v for k, v in table["cocktail"].items() if k in recipes}
    for key, aliases in EXTRA.items():
        table["taste"].setdefault(key, []).extend(aliases)
    return table


def make_language(table, forms):
    aliases = [a for values in table.values() for items in values.values() for a in items]
    short_words = ["лайк", "дизлайк", "миксеры", "аналоги", "прайс", "справка"]
    return Language(table, Spelling(forms + aliases + short_words))


def append_aliases(table, pairs):
    for key, value in pairs:
        table.setdefault(key, []).append(value)
