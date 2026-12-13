"""ЛР7. История операций беседы: журнал шагов, снимки данных, отмена и возврат правок."""
from copy import deepcopy
from dataclasses import dataclass
import re

from .language import words

SHOW = r"(?:покажи |выведи |открой )?(?:мою |всю |нашу )?истори[юяи](?: (?:запросов|операций|изменений|диалога|беседы))?|что я (?:спрашивал|делал|менял)"
UNDO = r"(?:отмени|откати|отменить|верни как было)(?: (?:последнее|последнюю|последний))?(?: (?:изменение|правку|действие|операцию|шаг))?"
REDO = r"(?:верни|вернуть|повтори) (?:отмененное|отмененную правку|отмененное изменение|отмененную операцию)"
REPEAT = r"повтори(?: (?:запрос|вопрос|шаг))? (?:номер )?(\d+)|повтори (последний|прошлый|предыдущий) (?:запрос|вопрос)"
CLEAR = r"(?:очисти|сотри|удали) историю(?: (?:запросов|операций|беседы))?"
COMMANDS = (("show", SHOW), ("undo", UNDO), ("redo", REDO), ("repeat", REPEAT), ("clear", CLEAR))


@dataclass(frozen=True)
class Turn:
    number: int
    question: str
    key: str
    action: str
    answer: str
    changed: bool


def command(raw):
    """Имя команды истории и номер шага, если реплика является такой командой."""
    text = " ".join(words(raw))
    found = ((name, re.fullmatch(pattern, text)) for name, pattern in COMMANDS)
    return next(((name, step(m)) for name, m in found if m and text), None)


def step(match):
    groups = [g for g in match.groups() if g]
    return (int(groups[0]) if groups[0].isdigit() else -1) if groups else None


def snapshot(s):
    return {"drinks": dict(s.drinks), "recipes": deepcopy(s.recipes), "groups": set(s.groups),
            "ratings": dict(s.ratings), "filters": deepcopy(s.filters)}


def restore(s, data):
    s.drinks, s.recipes, s.groups = dict(data["drinks"]), deepcopy(data["recipes"]), set(data["groups"])
    s.ratings, s.filters, s.pending = dict(data["ratings"]), deepcopy(data["filters"]), None
    s.invalidate()


class Journal:
    """Шаги беседы по порядку. Для шагов, изменивших данные, хранится снимок до изменения."""

    def __init__(self):
        self.turns, self.undo, self.redo = [], [], []

    def record(self, question, reply, before, after):
        turn = self.note(question, reply, before != after)
        if turn.changed:
            self.undo.append((turn, before))
            self.redo.clear()

    def note(self, question, reply, changed=False):
        self.turns.append(Turn(len(self.turns) + 1, question, reply.key, reply.action, reply.text, changed))
        return self.turns[-1]

    def back(self, s):
        turn, before = self.undo.pop()
        self.redo.append((turn, snapshot(s)))
        restore(s, before)
        return turn

    def forward(self, s):
        turn, after = self.redo.pop()
        self.undo.append((turn, snapshot(s)))
        restore(s, after)
        return turn

    def find(self, number):
        asked = [t for t in self.turns if t.key != "history"]
        chosen = asked[-1:] if number == -1 else [t for t in asked if t.number == number]
        return chosen[0] if chosen else None

    def clear(self):
        self.turns.clear(), self.undo.clear(), self.redo.clear()

    def listing(self, limit=12):
        shown = self.turns[-limit:]
        lines = [f"{t.number}. «{t.question}» — {LABELS.get(t.key, t.key)}{' (изменены данные)' if t.changed else ''}" for t in shown]
        return "История беседы пуста." if not lines else "История беседы.\n" + "\n".join(lines)


LABELS = {"domain": "предметная область", "abilities": "возможности и профиль", "recommend": "поиск и рекомендации",
          "compare": "сравнение", "modify": "изменение данных", "refuse": "нет ответа", "history": "история операций"}
