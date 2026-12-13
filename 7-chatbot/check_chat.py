"""Оценка маршрутизации. Каждая формулировка задаётся в новой беседе."""
import argparse
from collections import Counter

from bootstrap import HERE as ROOT
from chatbot.bot import Chatbot
from chatbot.state import read
from dialogue.corpus import Corpus

DATA = ROOT.parent / "5-dialogue" / "data"
ACTIONS = {
    "domain": ["definition", "fact", "taxonomy", "fact", "taxonomy", "recipe"],
    "abilities": ["help", "personalize", "buy", "size", "filters", "dislikes"],
    "recommend": ["profile", "filter", "filter", "profile", "coffee", "substitute", "mix"],
    "compare": ["pair"] * 6, "modify": ["edit"] * 6,
    "refuse": ["shop", "shop", "unavailable", "unavailable", "unavailable", "unavailable"],
}


def cases():
    for s in Corpus.load(DATA / "questions.json").samples():
        yield s.kind, s.text, s.label, ACTIONS[s.label][int(s.question.split(".")[1])-1]
    for spec in read(DATA / "control.json")["samples"]:
        yield "контроль", spec["text"], spec["label"], None


def check(row, counts, verbose):
    group, text, key, action = row
    reply = Chatbot(ROOT).answer(text)
    correct = reply.key == key and (action is None or reply.action == action)
    counts[group, correct] += 1
    show(row, reply, correct, verbose)


def show(row, reply, correct, verbose):
    if verbose or not correct:
        print(f"{'OK' if correct else 'ОШИБКА'} {row[1]} [{row[2]}/{row[3]} → {reply.key}/{reply.action}] {reply.text}")


def main():
    verbose = options()
    counts = Counter()
    for row in cases():
        check(row, counts, verbose)
    return summarize(counts)


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="показать каждый ответ")
    return parser.parse_args().all


def summarize(counts):
    for group in dict.fromkeys(g for g, _ in counts):
        print(f"{group}: {counts[group, True]}/{counts[group, True] + counts[group, False]}")
    return int(any(n for (_, ok), n in counts.items() if not ok))


if __name__ == "__main__":
    raise SystemExit(main())
