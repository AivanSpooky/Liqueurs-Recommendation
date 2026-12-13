"""Диалоговая сессия и маршрутизация. В результате доступны класс, объяснение разбора и история."""
from dataclasses import dataclass, replace
import re
from recsys.recommend.types import ValidationError

from . import answers, edits, history, pick
from .intent import SHORT_COMPARE, SHORT_FACT, SHORT_MIX, SHORT_RATING, SHORT_RECIPE, decision
from .language import Question
from .state import Session

CLASSES = {"domain": "1 · Предметная область", "abilities": "2 · Возможности и профиль",
           "recommend": "3 · Поиск и рекомендации", "compare": "4 · Сравнение",
           "modify": "5 · Изменение данных", "refuse": "6 · Нет ответа", "history": "История операций"}
DEFINITION = "Ликёр — подслащённый алкогольный напиток с выраженным вкусом основы или ароматических компонентов."
HANDLERS = {"fact": answers.fact, "recipe": answers.recipe, "taxonomy": answers.taxonomy,
            "definition": lambda q, s: DEFINITION, "edit": edits.edit, "mark": edits.rate, "pair": answers.compare,
            "extreme": pick.extreme, "try": pick.try_drink, "pairing": pick.pairing, "coffee": lambda q, s: pick.coffee(s), "mix": pick.mix, "substitute": pick.substitute,
            "profile": pick.profile, "filter": pick.search}


@dataclass(frozen=True)
class Reply:
    key: str
    action: str
    text: str
    question: Question | None = None

    def explanation(self):
        q = self.question
        if q is None:
            return CLASSES[self.key]
        return f"{CLASSES[self.key]} | {self.action} | леммы: {q.lemmas} | {slots_text(q)} | исправления: {q.corrections or '—'}"


def slots_text(q):
    slots = (*q.ids, *q.cocktails, *q.tastes, *q.countries, *(answers.FIELDS[k][1] for k in answers.fields(q)))
    limits = [m[0] for m in pick.LIMIT.finditer(q.text)]
    return "объекты и условия: " + (", ".join((*slots, *limits, *q.commands)) or "—")


class Chatbot:
    def __init__(self, root):
        self.session, self.journal = Session(root), history.Journal()

    def answer(self, raw):
        found = history.command(raw)
        return self.operate(*found, raw) if found else self.logged(raw)

    def logged(self, raw):
        before = history.snapshot(self.session)
        reply = self.turn(raw)
        self.journal.record(raw, reply, before, history.snapshot(self.session))
        return reply

    def operate(self, name, number, raw):
        reply = getattr(self, "history_" + name)(number)
        if name in ("undo", "redo") and reply.action == name:
            self.journal.note(raw, reply, changed=True)
        return reply

    def history_show(self, number):
        return Reply("history", "show", self.journal.listing())

    def history_clear(self, number):
        self.journal.clear()
        return Reply("history", "clear", "История беседы очищена. Данные и отметки остались как есть, но отменить прошлые правки уже нельзя.")

    def history_undo(self, number):
        if not self.journal.undo:
            return Reply("history", "nothing", "Отменять нечего. Изменений данных нет или они уже отменены.")
        turn = self.journal.back(self.session)
        return Reply("history", "undo", f"Отменён шаг {turn.number} «{turn.question}». Данные вернулись к состоянию до него.")

    def history_redo(self, number):
        if not self.journal.redo:
            return Reply("history", "nothing", "Возвращать нечего. Отменённых изменений нет.")
        turn = self.journal.forward(self.session)
        return Reply("history", "redo", f"Снова применён шаг {turn.number} «{turn.question}».")

    def history_repeat(self, number):
        turn = self.journal.find(number)
        if turn is None:
            return Reply("history", "nothing", "Такого шага в истории нет. Список шагов покажет команда «история».")
        reply = self.logged(turn.question)
        return replace(reply, text=f"Повтор шага {turn.number} «{turn.question}». " + reply.text)

    def turn(self, raw):
        if raw.strip().casefold() == "/отмена":
            self.session.pending = None
            return Reply("abilities", "cancel", "Уточнение отменено.")
        return self.continue_turn(raw) if raw.strip() else Reply("refuse", "empty", "Введите вопрос о ликёрах или коктейлях.")

    def continue_turn(self, raw):
        q = self.session.language.parse(raw)
        return self.respond(self.context(q))

    def context(self, q):
        pending, self.session.pending = self.session.pending, None
        if pending and self.is_fragment(q, pending[1]):
            return self.session.language.parse(completed(pending[1], q))
        return self.reference(q)

    def reference(self, q):
        if q.ids and self.session.last_fields and re.fullmatch(r"(?:а у? ?|у )L\d+", q.tagged):
            return self.session.language.parse(q.raw + " " + " ".join(self.session.last_fields))
        return self.omitted_object(q)

    def omitted_object(self, q):
        short = re.fullmatch(rf"{SHORT_FACT}|{SHORT_MIX}|{SHORT_RATING}", q.text)
        ids = self.session.last
        if short and not q.ids and len(ids) == 1:
            return self.session.language.parse(f"{q.raw} {ids[0]}")
        return resolve_reference(q, ids)

    def is_fragment(self, q, previous):
        rest = re.sub(r"\bL\d+\b|\b(и|или|с|ликер|на)\b", "", q.tagged)
        if re.fullmatch(SHORT_RECIPE, previous.casefold().strip(" ?.!")):
            return self.session.language.bare_cocktail(q)
        return (q.ids and not rest.strip()) or re.fullmatch(r"-?\d+(?:[.,]\d+)?(?: %)?", q.text)

    def respond(self, q):
        if q.doubts and not q.ids:
            return self.issue("domain", "doubt", q, answers.Clarify(doubt(q.doubts[0], self.session)))
        follow_up = q.has(r"^(?:что (?:еще )?(?:посоветуешь|попробовать)|дай рекомендации)$")
        return self.execute(*(("recommend", "profile") if follow_up else decision(q, self.session)), q)

    def execute(self, key, action, q):
        try:
            text = dispatch(key, action, q, self.session)
        except (answers.Clarify, answers.Unavailable, ValidationError) as error:
            return self.issue(key, action, q, error)
        return self.finish(key, action, q, text)

    def finish(self, key, action, q, text):
        self.session.last_fields = [answers.FIELDS[k][1] for k in answers.fields(q)] if action == "fact" else ()
        self.session.last = tuple(i for i in q.ids if i in self.session.drinks) if key != "refuse" else ()
        return Reply(key, action, text, q)

    def issue(self, key, action, q, exc):
        if isinstance(exc, answers.Unavailable):
            return Reply("refuse", action, str(exc), q)
        self.session.pending = ("clarify", q.raw)
        return Reply(key, action, str(exc), q)


def doubt(keys, s):
    names = [s.recipes[k[2:]]["name"] if k.startswith("c:") else s.drinks[k].name for k in keys]
    return "Не уверен в названии. Вы имели в виду " + " или ".join(names) + "?"


def resolve_reference(q, ids):
    if q.ids:
        return q
    pair_followup = len(ids) == 2 and q.text.startswith("а ") and re.fullmatch(SHORT_COMPARE, q.text)
    explicit_reference = q.has(r"\b(у него|в нем|у нее|у них|между ними|из них)\b")
    return replace(q, ids=ids) if pair_followup or explicit_reference else q


def completed(previous, q):
    number = r"(?<![\w-])-?\d+(?:[.,]\d+)?(?!\w)"
    if not q.ids and re.search(number, previous):
        return re.sub(number, q.text.split()[0], previous, count=1)
    return previous + " " + q.raw


def dispatch(key, action, q, s):
    if key == "refuse":
        return answers.refuse(action, q, s)
    if key == "abilities":
        return answers.abilities(action, q, s)
    return HANDLERS[action](q, s)
