"""Проверки ответа и контекста через тот же фасад, что и консоль."""
import unittest

from tests.support import ROOT
from chatbot.bot import Chatbot
from check_chat import cases

# В каждой группе реплики идут подряд. Последние два поля — класс и фрагмент ответа.
SCENES = {

    "short_facts": [
        ("Б-52?", "domain", "Kahlúa"),
        ("Рецепт?", "domain", "Какой коктейль"),
        ("Маргарита", "domain", "сок лайма"),
        ("Сахар?", "domain", "О каком ликёре"),
        ("Бейлиз", "domain", "224 г/л"),
        ("А Амарула?", "domain", "200 г/л"),
        ("Крепость?", "domain", "17 %"),
        ("Вкус?", "domain", "Сливочные"),
        ("Страна?", "domain", "ЮАР")],
    "short_profile": [
        ("Команды?", "abilities", "сравнить"),
        ("Егерь?", "domain", "35 %"),
        ("Лайк?", "abilities", "отметки нет"),
        ("Лайк Егерь?", "abilities", "отметки нет"),
        ("+лайк Егерь", "modify", "поставлен лайк"),
        ("Лайк?", "abilities", "Да."),
        ("+дизлайк Егерь", "modify", "поставлен дизлайк"),
        ("Дизлайк?", "abilities", "Да."),
        ("Фильтры?", "abilities", "крепость")],
    "short_selection": [
        ("К кофе?", "recommend", "Baileys"),
        ("Сладкие из Италии", "recommend", "Disaronno"),
        ("Травяные > 40%", "recommend", "Chartreuse Verte"),
        ("Кокосовые", "recommend", "Malibu"),
        ("Бейлиз, аналоги?", "recommend", "Amarula"),
        ("Малибу с чем?", "recommend", "ананасовый сок"),
        ("Миксеры?", "recommend", "ананасовый сок")],
    "short_comparison": [
        ("Слаще?", "compare", "два ликёра"),
        ("Бейлиз", "compare", "два ликёра"),
        ("Амарула", "compare", "224 г/л"),
        ("Крепость?", "domain", "О каком ликёре"),
        ("Егермейстер", "domain", "35 %"),
        ("Шартрез или Егерь?", "compare", "сходство"),
        ("А крепче?", "compare", "выше у Chartreuse Verte")],
    "short_refusals": [
        ("Бейлиз?", "domain", "224 г/л"),
        ("Прайс?", "refuse", "нет цен"),
        ("Крепость?", "domain", "О каком ликёре"),
        ("Калуа", "domain", "16 %"),
        ("Калории?", "refuse", "сведений"),
        ("Столица Франции?", "refuse", "сведений"),
        ("Погода?", "refuse", "только на вопросы о ликёрах")],
    "price_vs_profile": [
        ("Сколько стоит ликёр Егермейстер?", "refuse", "нет цен"),
        ("Стоит ли лайк на ликёре Егермейстер?", "abilities", "отметки нет"),
        ("Поставь лайк на Егермейстер", "modify", "поставлен лайк"),
        ("А есть ли у меня лайк на Егере?", "abilities", "Jägermeister: лайк"),
        ("Сними лайк с Егермейстера", "modify", "отметка снята")],
    "typos": [
        ("Сколькко градуссов в Егермейстере?", "domain", "35 %"),
        ("Каков процент спирта в Шартрезе?", "domain", "55 %"),
        ("Что можно положить вместо Cointreu в Маргариту?", "recommend", "Grand Marnier")],
    "clarification": [
        ("Какая крепость?", "domain", "О каком ликёре"),
        ("Калуа", "domain", "16 %"),
        ("А у Шартреза?", "domain", "55 %"),
        ("Сколько в нём сахара?", "domain", "250 г/л"),
        ("Сравни Бейлиз", "compare", "два ликёра"),
        ("Амарула", "compare", "сходство")],
    "polarity": [
        ("Мне понравился Fernet-Branca, но не понравился Jägermeister. Что посоветуешь?", "recommend", "+ Fernet-Branca, − Jägermeister"),
        ("Стоит ли дизлайк на Фернете?", "abilities", "лайк"),
        ("Что ещё посоветуешь?", "recommend", "Amaro Montenegro")],
    "filters": [
        ("Найди травяной ликёр крепче 40 градусов", "recommend", "Chartreuse Verte (55"),
        ("Покажи кокосовые ликёры", "recommend", "Malibu"),
        ("Найди ликёр с сахаром от 392 до 394 г/л", "recommend", "Kahlúa"),
        ("Хочу ореховый ликёр от 90 %", "recommend", "Точных совпадений")],
    "edit": [
        ("Измени крепость Калуа на -5", "modify", "0–100"),
        ("Какая крепость у Калуа?", "domain", "16 %"),
        ("Поменяй крепость Калуа на 20,5 %", "modify", "обновлено"),
        ("Сколько градусов в Kahlúa?", "domain", "20.5 %"),
        ("Сравни крепость Калуа и Бейлиса", "compare", "выше у Kahlúa")],
    "new_card": [
        ("Добавь в каталог ликёр Aperol", "modify", "«Aperol»"),
        ("Италия; Автор; 150; 200; 0,7; да; нет; Averna", "modify", "0–100"),
        ("Италия; Автор; 11; 200; 0,7; да; нет; Averna", "modify", "добавлен Aperol"),
        ("Какова крепость у Aperol?", "domain", "11 %"),
        ("Сколько ликёров в твоей базе?", "abilities", "31 ликёр"),
        ("Удали Aperol из каталога", "modify", "удалён Aperol"),
        ("Сколько ликёров в твоей базе?", "abilities", "30 ликёр")],
    "new_recipe": [
        ("Добавь коктейль «Вечер»: Baileys, молоко", "modify", "Добавлен коктейль"),
        ("Что входит в коктейль Вечер?", "domain", "молоко"),
        ("Удали Бейлиз из базы", "modify", "удалён Baileys"),
        ("Что входит в коктейль Вечер?", "refuse", "сведений"),
        ("Какой состав у Б-52?", "refuse", "сведений")],
    "catalog_edits": [
        ("Внеси Aperol в базу", "modify", "восемь полей"),
        ("/отмена", "abilities", "отменено"),
        ("Добавь группу вкуса «Медовые»", "modify", "Добавлена"),
        ("Перечисли виды ликёров", "domain", "Медовые"),
        ("Поменяй страну у Amarula на ЮАР", "modify", "обновлено"),
        ("Из какой страны Амарула?", "domain", "ЮАР")],
    "domain_bounds": [
        ("Можно через тебя купить ликёр?", "abilities", "Оформить покупку"),
        ("Как приготовить Б-52?", "domain", "Kahlúa"),
        ("Что добавить в кофе?", "recommend", "Baileys"),
        ("С чем смешать Малибу?", "recommend", "ананасовый сок"),
        ("Можно ли Бейлиз с антибиотиками?", "refuse", "лекарствами"),
        ("Найди адвоката для суда", "refuse", "сведений"),
        ("Какая погода в Москве?", "refuse", "только на вопросы о ликёрах"),
        ("Расскажи про теорему Пифагора", "refuse", "сведений"),
        ("", "refuse", "Введите вопрос")],
}


class ChatTest(unittest.TestCase):
    def test_scenes(self):
        for name, steps in SCENES.items():
            bot = Chatbot(ROOT)
            for text, key, fragment in steps:
                with self.subTest(scene=name, text=text):
                    self.check_reply(bot.answer(text), key, fragment)

    def check_reply(self, reply, key, fragment):
        self.assertEqual(reply.key, key, reply.text)
        self.assertIn(fragment, reply.text)

    def test_lab5(self):
        for group, text, key, action in cases():
            with self.subTest(group=group, text=text):
                reply = Chatbot(ROOT).answer(text)
                self.assertEqual((key, action or reply.action), (reply.key, reply.action))

    def test_inclusive_boundary(self):
        bot = Chatbot(ROOT)
        self.assertNotIn("Génépi", bot.answer("Найди травяной ликёр крепче 40 градусов").text)
        self.assertIn("Génépi", bot.answer("Найди травяной ликёр не слабее 40 градусов").text)

    def test_isolation(self):
        first = Chatbot(ROOT)
        first.answer("Удали Midori из базы")
        self.assertNotIn("L18", first.session.drinks)
        self.assertIn("L18", Chatbot(ROOT).session.drinks)
