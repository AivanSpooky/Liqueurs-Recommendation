"""Расстояния, пороги и поиск искажённых названий."""
import json
import unittest

from tests.support import ROOT
from typos.corrector import NameCorrector
from typos.distance import damerau_levenshtein, levenshtein
from typos.threshold import stepped

LEXICON = json.loads((ROOT.parent / "5-dialogue" / "data" / "lexicon.json").read_text(encoding="utf-8"))


class DistanceTest(unittest.TestCase):
    def test_classic_values(self):
        self.assertEqual(levenshtein("kitten", "sitting"), 3)
        self.assertEqual(damerau_levenshtein("", "abc"), 3)

    def test_transposition_costs_one(self):
        self.assertEqual(levenshtein("шартерз", "шартрез"), 2)
        self.assertEqual(damerau_levenshtein("шартерз", "шартрез"), 1)


class ThresholdTest(unittest.TestCase):
    def test_steps(self):
        self.assertEqual([stepped(n) for n in (3, 4, 5, 6, 8, 9, 12)], [0, 1, 1, 2, 2, 3, 3])


class CorrectorTest(unittest.TestCase):
    corrector = NameCorrector(LEXICON["liqueur"])

    def test_typo_and_case_ending(self):
        self.assertEqual(self.corrector.best("егермейсетра"), "L03")
        self.assertEqual(self.corrector.best("куантра"), "L08")

    def test_short_name_tolerates_one_error_only(self):
        self.assertEqual(self.corrector.best("калуя"), "L25")
        self.assertIsNone(self.corrector.best("кола"))

    def test_two_word_name(self):
        tokens = "сколько сахара в гран марнъе".split()
        match, = self.corrector.scan(tokens, lambda i: False)
        self.assertEqual((match.start, match.end, match.candidates[0].key), (3, 5, "L10"))


if __name__ == "__main__":
    unittest.main()
