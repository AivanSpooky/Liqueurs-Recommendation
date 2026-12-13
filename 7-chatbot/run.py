"""Диалоговая система ЛР7.

python run.py                — веб-интерфейс http://127.0.0.1:8007/ (как в ЛР3 и ЛР4)
python run.py --console      — беседа в консоли, /помощь /отмена /выход
python run.py --explain "Вопрос 1" "Вопрос 2"  — одна беседа из готовых реплик с разбором
"""
import argparse
import sys
from pathlib import Path

import bootstrap  # подключает библиотеки ЛР3–ЛР6 и ЛР8
from chatbot.bot import Chatbot

ROOT = Path(__file__).resolve().parent


def lines():
    while True:
        try:
            yield input("\nВы> ")
        except (EOFError, KeyboardInterrupt):
            return


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--console", action="store_true", help="беседа в консоли вместо браузера")
    parser.add_argument("--explain", action="store_true", help="показывать класс, леммы, слоты и исправления")
    parser.add_argument("--port", type=int, default=8007)
    return browser_flag(parser).parse_args()


def browser_flag(parser):
    parser.add_argument("--no-browser", action="store_true", help="не открывать браузер автоматически")
    parser.add_argument("questions", nargs="*", help="реплики одной беседы")
    return parser


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = arguments()
    console(args) if args.console or args.questions else web(args)


def web(args):
    from recsys.web.http import serve
    from web.api import create_app
    serve(create_app(ROOT), "127.0.0.1", args.port, open_browser=not args.no_browser)


def console(args):
    bot = Chatbot(ROOT)
    if not args.questions:
        print("Чат о ликёрах. Например: «Сколько градусов в Егермейстере?»  /помощь  /отмена  /выход  история  отмени")
    converse(bot, args.questions or lines(), args.explain)


def converse(bot, stream, explain):
    for question in stream:
        if question.strip().casefold() in ("/выход", "выход", "/exit"):
            break
        reply = bot.answer("Что ты умеешь?" if question.strip() == "/помощь" else question)
        print(reply.text + ("\n  " + reply.explanation() if explain else ""))


if __name__ == "__main__":
    main()
