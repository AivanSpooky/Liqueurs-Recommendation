"""Разбор вопросов: термы с «не»/«очень», числа, омонимы «стоит», отказы."""
import unittest

from tests.support import qa


class TermTest(unittest.TestCase):
    def term(self, text: str) -> str:
        return qa().parse(text).term.key

    def test_plain_terms(self) -> None:
        self.assertEqual(self.term("какие ликёры сладкие"), "sweet")
        self.assertEqual(self.term("дай сухой ликёр"), "not_sweet")

    def test_modifiers(self) -> None:
        self.assertEqual(self.term("посоветуй не очень сладкий ликёр"), "not_very")
        self.assertEqual(self.term("найди очень сладкий ликёр"), "very_sweet")
        self.assertEqual(self.term("что-нибудь приторно сладкое"), "sickly")
        self.assertEqual(self.term("ликёр совсем не сладкий"), "very_not")

    def test_moderate_is_one_term(self) -> None:
        self.assertEqual(self.term("умеренно сладкие ликёры"), "medium")
        self.assertEqual(self.term("ликёры средней сладости"), "medium")

    def test_conflict_of_two_terms(self) -> None:
        query = qa().parse("сладкий ликёр без сахара")
        self.assertEqual((query.kind, query.reason), ("refuse", "conflict"))


class NumericTest(unittest.TestCase):
    def test_ge_le_qe(self) -> None:
        self.assertEqual((qa().parse("ликёры слаще 300").low,), (300.0,))
        self.assertEqual(qa().parse("напитки не слаще 200").high, 200.0)
        self.assertEqual(qa().parse("сахар около 250").low, 225.0)

    def test_interval(self) -> None:
        query = qa().parse("ликёры от 200 до 300 г/л")
        self.assertEqual((query.low, query.high), (200.0, 300.0))


class HomonymTest(unittest.TestCase):
    """«Стоит», «не» и сравнительная форма различаются по контексту."""

    def test_stoit_price_vs_worth(self) -> None:
        self.assertEqual(qa().parse("сколько стоит Baileys").reason, "price")
        self.assertEqual(qa().parse("стоит ли лайкать Malibu").reason, "worth")

    def test_ne_is_not_always_term(self) -> None:
        self.assertEqual(qa().parse("не сладкий ликёр").term.key, "not_sweet")
        self.assertEqual(qa().parse("мне нравится сладкий").reason, "worth")

    def test_slashe_number_vs_compare(self) -> None:
        self.assertEqual(qa().parse("ликёры слаще 300").kind, "range")
        self.assertEqual(qa().parse("что слаще: Baileys или Amarula").reason, "compare")


class KindTest(unittest.TestCase):
    def test_lookup_and_top(self) -> None:
        self.assertEqual(qa().parse("насколько сладкий Baileys").kind, "lookup")
        self.assertEqual(qa().parse("самый сладкий ликёр").kind, "top")

    def test_other_feature_and_foreign(self) -> None:
        self.assertEqual(qa().parse("какие ликёры крепкие").reason, "feature")
        self.assertEqual(qa().parse("найди сладкое вино").reason, "foreign")


if __name__ == "__main__":
    unittest.main()
