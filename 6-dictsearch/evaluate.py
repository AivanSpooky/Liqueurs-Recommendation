"""Проверка разбора вопросов ЛР6: корпус способов задания и контрольные фразы.

Запуск: python evaluate.py — пишет out/summary.csv, out/errors.csv, out/answers.csv.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import bootstrap  # noqa: F401, E402 — лексикон ЛР5

from dictqa.parser import Query  # noqa: E402
from dictqa.service import DictQA  # noqa: E402

DATA, OUT = ROOT / "data", ROOT / "out"
Sample = tuple[str, str, str, str, dict]  # способ, id, вид, текст, expect


def samples() -> list[Sample]:
    data = json.loads((DATA / "questions.json").read_text(encoding="utf-8"))
    rows = [(w["title"], q["id"], kind, t, q["expect"]) for w in data["ways"] for q in w["questions"]
            for kind, t in [("вопрос", q["text"]), *[( "парафраз", p) for p in q["paraphrases"]]]]
    return rows + [("контроль", c["id"], "контроль", c["text"], c["expect"]) for c in data["control"]]


def ok(query: Query, expect: dict) -> bool:
    parts = [query.kind == expect["kind"], _term(query, expect), _numeric(query, expect), _rest(query, expect)]
    return all(parts)


def _term(query: Query, expect: dict) -> bool:
    wanted = expect.get("terms") or ([expect["term"]] if expect.get("term") else [])
    return all(k in {t.key for t in query.terms} for k in wanted)


def _numeric(query: Query, expect: dict) -> bool:
    return all(getattr(query, k) == v for k, v in expect.items() if k in ("low", "high"))


def _rest(query: Query, expect: dict) -> bool:
    reason = not expect.get("reason") or query.reason == expect["reason"]
    return reason and (not expect.get("object") or query.object_id == expect["object"])


def detail(query: Query) -> str:
    bits = [query.reason, query.term.key if query.term else "", query.object_id or ""]
    return ";".join(b for b in bits if b) or f"{query.low}–{query.high}"


def write(name: str, header: list[str], rows: list[list[object]]) -> None:
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([header, *rows])


def _echo(rows: list[Sample], wrong: list) -> None:
    print(f"разобрано верно: {len(rows) - len(wrong)}/{len(rows)}; ошибок: {len(wrong)}")
    for s, q in wrong:
        print(f"  x {s[1]} {s[3]!r}: ожидали {s[4]}, получили {q.kind}:{detail(q)}")


def _save(rows: list[Sample], results: list, wrong: list) -> None:
    groups = sorted({s[0] for s in rows})
    write("summary.csv", ["способ", "верно", "всего"], [[g, sum(ok(q, s[4]) for s, q, _ in results if s[0] == g), sum(1 for s in rows if s[0] == g)] for g in groups])
    write("errors.csv", ["id", "текст", "expect", "разбор"], [[s[1], s[3], s[4], f"{q.kind}:{detail(q)}"] for s, q in wrong])
    write("answers.csv", ["id", "вопрос", "вид", "ответ"], [[s[1], s[3], q.kind, r.text.replace("\n", " | ")] for s, q, r in results])
    _echo(rows, wrong)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    qa, rows = DictQA.load(ROOT), samples()
    results = [(s, qa.parse(s[3]), qa.answer(s[3])) for s in rows]
    _save(rows, results, [(s, q) for s, q, _ in results if not ok(q, s[4])])


if __name__ == "__main__":
    main()
