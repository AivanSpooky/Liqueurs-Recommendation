"""Диалоговая сессия и маршрутизация. В результате доступны класс и объяснение разбора."""
from dataclasses import dataclass, replace
import re
from recsys.recommend.types import ValidationError

from . import answers, edits, pick
from .intent import SHORT_COMPARE, SHORT_FACT, SHORT_MIX, SHORT_RATING, SHORT_RECIPE, decision
from .language import Question
from .state import Session

CLASSES = {"domain": "1 · Предметная область", "abilities": "2 · Возможности и профиль",
           "recommend": "3 · Поиск и рекомендации", "compare": "4 · Сравнение",
           "modify": "5 · Изменение данных", "refuse": "6 · Нет ответа"}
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
        self.session = Session(root)

    def answer(self, raw):
        if raw.strip().casefold() == "/отмена":
            self.session.pending = None
            return Reply("abilities", "cancel", "Уточнение отменено.")
        return self.continue_turn(raw) if raw.strip() else Reply("refuse", "empty", "Введите вопрос о ликёрах или коктейлях.")

    def continue_turn(self, raw):
        s = self.session
        if s.pending and s.pending[0] == "card":
            return self.card(raw, s.pending[1])
        q = s.language.parse(raw)
        return self.respond(self.context(q))

    def card(self, raw, name):
        try:
            return Reply("modify", "card", edits.fill_card(self.session, name, raw))
        except (answers.Clarify, answers.Unavailable) as exc:
            return Reply("modify", "card", str(exc) + " Можно повторить ввод или ввести /отмена.")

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
        s = self.session
        key, action = decision(q, s)
        if q.has(r"^(?:что (?:еще )?(?:посоветуешь|попробовать)|дай рекомендации)$"):
            key, action = "recommend", "profile"
        return self.execute(key, action, q)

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
