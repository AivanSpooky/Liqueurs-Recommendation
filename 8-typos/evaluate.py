"""Проверка исправления опечаток в названиях ликёров и коктейлей.

python evaluate.py — таблицы в out/ и рисунок out/thresholds.png.
Искажённые названия генерируются с фиксированным зерном, поэтому числа воспроизводятся.
"""
import csv
import json
import sys
from collections import Counter

import bootstrap
from dialogue.corpus import Corpus
from dialogue.text import plain
from typos.corrector import NameCorrector
from typos.distance import damerau_levenshtein, levenshtein
from typos.noise import variants
from typos.threshold import STRATEGIES, stepped

DATA, OUT = bootstrap.LR5 / "data", bootstrap.HERE / "out"
PER_NAME, SEED, ERRORS = 6, 2026, (1, 2, 3)
OUTCOMES = ("верно", "неверно", "неоднозначно", "не найдено")


def aliases():
    lex = json.loads((DATA / "lexicon.json").read_text(encoding="utf-8"))
    return {**lex["liqueur"], **{f"c:{k}": v for k, v in lex["cocktail"].items()}}


def samples(table, errors):
    """(искажение, верный ключ, виды правок) для каждого названия, где больше трёх букв."""
    known = {a for values in table.values() for a in values}
    rows = ((w, key, kinds) for key, values in table.items() for a in values if sum(map(str.isalpha, a)) > 3
            for w, kinds in variants(a, errors, PER_NAME, SEED))
    return [row for row in rows if row[0] not in known]


def outcome(corrector, typo, key):
    keys = {c.key for c in corrector.candidates(typo)}
    if len(keys) != 1:
        return "неоднозначно" if keys else "не найдено"
    return "верно" if keys == {key} else "неверно"


def score(corrector, rows):
    return Counter(outcome(corrector, typo, key) for typo, key, _ in rows)


def ordinary_words(table):
    """Слова вопросов ЛР5, которые не являются названиями. На них правка была бы ложной."""
    names = {w for values in table.values() for a in values for w in a.split()}
    texts = (s.text for s in Corpus.load(DATA / "questions.json").samples())
    words = {w.strip("?.,!«»:;\"()") for t in texts for w in "".join(map(plain, t.casefold())).replace("ё", "е").split()}
    return sorted(w for w in words if len(w) > 3 and w.isalpha() and not any(w.startswith(n) for n in names))


def false_alarms(corrector, words):
    return sum(bool(corrector.candidates(w)) for w in words)


def strategy_rows(table, words):
    data = {e: samples(table, e) for e in ERRORS}
    for name, limit in STRATEGIES.items():
        corrector = NameCorrector(table, limit)
        yield name, {e: score(corrector, rows) for e, rows in data.items()}, false_alarms(corrector, words), len(words)


def write_strategies(rows):
    with open(OUT / "strategies.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["стратегия", "ошибок", *OUTCOMES, "всего", "ложные срабатывания", "обычных слов"])
        out.writerows([name, e, *(c[o] for o in OUTCOMES), sum(c.values()), fa, n] for name, by, fa, n in rows for e, c in by.items())


def transposition_rows(table):
    rows = [r for r in samples(table, 1) if r[2] == ["перестановка"]]
    for title, distance in (("Левенштейн", levenshtein), ("Дамерау — Левенштейн", damerau_levenshtein)):
        yield title, score(NameCorrector(table, stepped, distance), rows), len(rows)


def write_transpositions(rows):
    with open(OUT / "transpositions.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["расстояние", *OUTCOMES, "всего"])
        out.writerows([title, *(c[o] for o in OUTCOMES), n] for title, c, n in rows)


def plot(rows):
    from matplotlib import use, pyplot as plt
    use("Agg")
    figure, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    draw_outcomes(axes, rows), figure.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4)
    figure.tight_layout(rect=(0, 0.08, 1, 1)), figure.savefig(OUT / "thresholds.png", dpi=160)


COLORS = ("#2f7d4f", "#b3392f", "#b86e1c", "#bdb3a7")


def draw_outcomes(axes, rows):
    for ax, errors in zip(axes, ERRORS):
        draw_panel(ax, rows, errors)
        caption(ax, errors)


def draw_panel(ax, rows, errors):
    names, bottom = [r[0] for r in rows], [0.0] * len(rows)
    for outcome_name, color in zip(OUTCOMES, COLORS):
        bottom = bar(ax, names, [share(r[1][errors], outcome_name) for r in rows], bottom, (outcome_name, color))


def bar(ax, names, values, bottom, style):
    ax.barh(names, values, left=bottom, color=style[1], label=style[0])
    return [b + v for b, v in zip(bottom, values)]


def share(counter, name):
    return counter[name] / max(1, sum(counter.values()))


def caption(ax, errors):
    ax.set_title(f"Ошибок в названии: {errors}")
    ax.set_xlim(0, 1)
    ax.invert_yaxis() if errors == ERRORS[0] else None


def report(rows, transpositions):
    for name, by, fa, n in rows:
        cells = "  ".join(f"{e}: {by[e]['верно']}/{sum(by[e].values())}" for e in ERRORS)
        print(f"{name:20} верно {cells}   ложных срабатываний {fa}/{n}")
    for title, counter, n in transpositions:
        print(f"перестановки, {title}: верно {counter['верно']}/{n}")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    table = aliases()
    rows, transpositions = list(strategy_rows(table, ordinary_words(table))), list(transposition_rows(table))
    write_strategies(rows), write_transpositions(transpositions), plot(rows), report(rows, transpositions)


if __name__ == "__main__":
    main()
