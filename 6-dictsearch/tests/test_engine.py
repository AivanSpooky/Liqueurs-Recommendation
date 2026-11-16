"""Выборка словаря: диапазоны термов, топ, значение объекта."""
import unittest

from tests.support import qa


class SelectionTest(unittest.TestCase):
    def names(self, text: str) -> list[str]:
        return [h.entry.name for h in qa().answer(text).hits]

    def test_term_selection(self) -> None:
        self.assertIn("Fernet-Branca", self.names("какие ликёры несладкие"))
        self.assertIn("Kahlúa", self.names("приторно сладкий ликёр"))

    def test_empty_term(self) -> None:
        self.assertEqual(self.names("ликёры без сахара"), [])
        self.assertIn("нет ликёров", qa().answer("ликёры без сахара").text)

    def test_range_and_top(self) -> None:
        self.assertIn("Fernet-Branca", self.names("ликёры до 100 г/л"))
        top = self.names("самый сладкий ликёр")
        self.assertEqual(len(top), 3)
        self.assertIn("Bols Crème de Menthe Green", top)


if __name__ == "__main__":
    unittest.main()
