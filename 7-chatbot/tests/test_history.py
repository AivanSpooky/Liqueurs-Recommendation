"""ЛР7. Операции с историей беседы и ЛР8. Опечатки в названиях внутри диалога."""
import unittest

from tests.support import ROOT
from chatbot.bot import Chatbot

# Реплики идут подряд в одной беседе. Последние два поля — класс и фрагмент ответа.
HISTORY = [
    ("Поставь фильтр крепче 40", "modify", "Поставлен фильтр"),
    ("+лайк Егерь", "modify", "поставлен лайк"),
    ("История", "history", "2. «+лайк Егерь»"),
    ("Отмени последнее изменение", "history", "Отменён шаг 2"),
    ("Лайк Егерь?", "abilities", "отметки нет"),
    ("Отмени", "history", "Отменён шаг 1"),
    ("Найди травяной ликёр", "recommend", "Jägermeister"),
    ("Отмени", "history", "Отменять нечего"),
    ("Верни отменённое", "history", "Снова применён шаг 1"),
    ("Найди травяной ликёр", "recommend", "С учётом фильтров"),
    ("Повтори запрос 8", "recommend", "Повтор шага 8 «Найди травяной ликёр»"),
    ("Повтори шаг 99", "history", "Такого шага"),
    ("Очисти историю", "history", "очищена"),
    ("Отмени", "history", "Отменять нечего"),
]

TYPOS = [
    ("Сколько градусов в Егермейсетре?", "domain", "35 %"),
    ("Что слаще, Бейлисс или Амарулла?", "compare", "224 г/л"),
    ("Расскажи про Куантра", "domain", "Cointreau"),
    ("Сколько сахара в гран марнъе?", "domain", "214 г/л"),
    ("Из чего Маргорита?", "domain", "Cointreau"),
    ("Сколько сахара в Шарт?", "refuse", "сведений"),
]

SWEETNESS = [
    ("Какие ликёры не очень сладкие?", "recommend", "Jägermeister"),
    ("Покажи приторные ликёры", "recommend", "Kahlúa"),
    ("Умеренно сладкие ликёры из Франции", "recommend", "Cointreau"),
    ("Несладкие травяные", "recommend", "Fernet-Branca"),
]


class DialogueTest(unittest.TestCase):
    def run_scene(self, steps):
        bot = Chatbot(ROOT)
        for text, key, fragment in steps:
            with self.subTest(text=text):
                self.check(bot.answer(text), key, fragment)

    def check(self, reply, key, fragment):
        self.assertEqual(reply.key, key, reply.text)
        self.assertIn(fragment, reply.text)

    def test_history(self):
        self.run_scene(HISTORY)

    def test_typos_in_names(self):
        self.run_scene(TYPOS)

    def test_sweetness_terms(self):
        self.run_scene(SWEETNESS)

    def test_undo_restores_filters(self):
        bot = Chatbot(ROOT)
        bot.answer("Поставь фильтр крепче 40")
        bot.answer("Отмени")
        self.assertIsNone(bot.session.filters)

    def test_domain_data_is_readonly(self):
        bot = Chatbot(ROOT)
        bot.answer("Измени крепость Калуа на 20 %")
        self.assertEqual(bot.session.drinks["L25"].abv, 16.0)
        bot.answer("Удали Midori из базы")
        self.assertIn("L18", bot.session.drinks)


if __name__ == "__main__":
    unittest.main()
