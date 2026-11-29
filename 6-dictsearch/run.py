"""Консольный чат ЛР6. Каждый аргумент — отдельная реплика в одной беседе."""
import argparse
from pathlib import Path

import bootstrap  # подключает библиотеки ЛР3–ЛР5
from chatbot.bot import Chatbot

ROOT = Path(__file__).resolve().parent


def lines():
    while True:
        try:
            yield input("\nВы> ")
        except (EOFError, KeyboardInterrupt):
            return


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--explain", action="store_true", help="показывать класс, леммы и слоты")
    parser.add_argument("questions", nargs="*", help="вопросы для демонстрации")
    return parser.parse_args()


def main():
    args, bot = arguments(), Chatbot(ROOT)
    if not args.questions:
        print("Чат о ликёрах. Например: «Сколько градусов в Егермейстере?»  /помощь  /отмена  /выход")
    converse(bot, args.questions or lines(), args.explain)


def converse(bot, stream, explain):
    for question in stream:
        if question.strip().casefold() in ("/выход", "выход", "/exit"):
            break
        reply = bot.answer("Что ты умеешь?" if question.strip() == "/помощь" else question)
        print(reply.text + ("\n  " + reply.explanation() if explain else ""))


if __name__ == "__main__":
    main()
