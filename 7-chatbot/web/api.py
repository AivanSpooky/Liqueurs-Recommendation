"""Веб-интерфейс диалоговой системы. Каркас HTTP и общие стили берутся из ЛР3."""
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from recsys.web.api import STATIC_DIR as LR3_STATIC
from recsys.web.http import Application, Response, Router, StaticFiles

from chatbot.bot import CLASSES, Chatbot, slots_text

STATIC_DIR = Path(__file__).resolve().parent / "static"
COOKIE = "liq_chat"
COMMANDS = {"/api/undo": "отмени", "/api/redo": "верни отменённое", "/api/show": "история", "/api/clear": "очисти историю"}


@dataclass
class Conversation:
    bot: Chatbot
    messages: list = field(default_factory=list)

    def ask(self, text):
        reply = self.bot.answer(text)
        self.messages.append({"who": "user", "text": text})
        self.messages.append({"who": "bot", "text": reply.text, "kind": CLASSES[reply.key], "details": details(reply)})


def details(reply):
    q = reply.question
    if q is None:
        return {"action": reply.action}
    fixes = [f"{a} → {b}" for a, b in q.corrections]
    return {"action": reply.action, "lemmas": q.lemmas, "slots": slots_text(q), "fixes": fixes}


class Store:
    """Беседы по cookie. Одна вкладка браузера — одна беседа, как запуск консольной версии."""

    def __init__(self, root):
        self.root, self.items, self.lock = root, {}, threading.Lock()

    def get(self, key):
        with self.lock:
            key = key if key in self.items else uuid.uuid4().hex
            return key, self.items.setdefault(key, Conversation(Chatbot(self.root)))

    def reset(self, key):
        with self.lock:
            self.items[key] = Conversation(Chatbot(self.root))


def state(conversation):
    bot = conversation.bot
    turns = [vars(t) | {"kind": CLASSES[t.key]} for t in bot.journal.turns]
    return {"messages": conversation.messages, "history": turns, "profile": profile(bot.session),
            "can_undo": bool(bot.journal.undo), "can_redo": bool(bot.journal.redo)}


def profile(session):
    marks = sorted(session.ratings.items())
    return {sign: [session.drinks[i].name for i, s in marks if s == sign and i in session.drinks] for sign in ("лайк", "дизлайк")}


class ChatApi:
    def __init__(self, root):
        self.store = Store(root)

    def routes(self):
        router = Router().add("GET", "/api/state", self.handler(lambda c, data: None)).add("POST", "/api/reset", self.reset)
        router.add("POST", "/api/ask", self.handler(lambda c, data: c.ask(str(data.get("text", "")))))
        router.add("POST", "/api/repeat", self.handler(lambda c, data: c.ask(f"повтори шаг {int(data.get('number', 0))}")))
        return self.commands(router)

    def commands(self, router):
        for path, text in COMMANDS.items():
            router.add("POST", path, self.handler(lambda c, data, text=text: c.ask(text)))
        return router

    def handler(self, action):
        return lambda request: self.respond(request, action)

    def respond(self, request, action):
        key, conversation = self.store.get(request.cookies.get(COOKIE))
        action(conversation, request.json() if request.method == "POST" else {})
        return Response.json(state(conversation), headers={"Set-Cookie": f"{COOKIE}={key}; Path=/; HttpOnly; SameSite=Lax"})

    def reset(self, request):
        key, _ = self.store.get(request.cookies.get(COOKIE))
        self.store.reset(key)
        return self.respond(request, lambda c, data: None)


def create_app(root):
    return Application(ChatApi(root).routes(), StaticFiles([STATIC_DIR, LR3_STATIC]))
