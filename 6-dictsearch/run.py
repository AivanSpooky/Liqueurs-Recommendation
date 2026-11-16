"""Диалоговый прототип ЛР6 «поиск по словарю»: python run.py — цикл вопрос–ответ."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import bootstrap  # noqa: F401, E402

from dictqa.service import DictQA  # noqa: E402

HINT = "Спросите про сладость ликёров, например: «найди умеренно сладкие ликёры», «что слаще всех», «сколько сахара в Бейлиз». Пустая строка — выход."


def _read() -> str:
    try:
        return input("\n> ").strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    qa = DictQA.load(ROOT)
    print(HINT) if len(sys.argv) < 2 else None
    for line in sys.argv[1:] or iter(_read, ""):
        print(qa.answer(line).text)


if __name__ == "__main__":
    main()
