"""Фасад диалогового ответа ЛР6: загрузка данных и answer(вопрос)."""
from __future__ import annotations

from pathlib import Path

from dialogue.lexicon import Lexicon  # ЛР5: алиасы ликёров и коктейлей

from .answer import Reply, answer
from .engine import Dictionary
from .markers import Markers
from .parser import Parser
from .terms import LinguisticVariable


class DictQA:
    """Прототип диалоговой системы «поиск по словарю» на тему сладости ликёров."""

    def __init__(self, dictionary: Dictionary, parser: Parser) -> None:
        self._dictionary, self._parser = dictionary, parser

    @classmethod
    def load(cls, root: Path) -> DictQA:
        data, lab5 = root / "data", root.parent / "5-dialogue" / "data"
        lingvar = LinguisticVariable.load(data / "terms.json", data / "lexicon.json")
        parser = Parser(Markers.load(data / "lexicon.json"), lingvar, Lexicon.load(lab5 / "lexicon.json"))
        return cls(Dictionary.load(data / "dictionary.json", lingvar), parser)

    def answer(self, question: str) -> Reply:
        return answer(self._parser.parse(question), self._dictionary)

    def parse(self, question: str):
        return self._parser.parse(question)
