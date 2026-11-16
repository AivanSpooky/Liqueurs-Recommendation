"""ДЕМОНСТРАЦИОННЫЕ ответы респондентов ЛР6 (заменить реальными анкетами).

Запуск: python anketa/make_responses.py — пишет anketa/responses/r1..r4.json.
Каждый «респондент» задан своими шестью границами между семью термами: на сетке
значений он голосует за терм своего интервала, а рядом с личной границей
(± NEAR г/л) — сразу за два соседних терма, как это делают люди на стыке понятий.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "anketa" / "anketa.json"
OUT = ROOT / "anketa" / "responses"
NEAR = 12  # зона неуверенности у личной границы, г/л

RESPONDENTS = {
    "r1": ("Респондент 1 — стандартная оценка", [50, 110, 190, 240, 290, 350]),
    "r2": ("Респондент 2 — «сладкоежка»", [40, 100, 175, 225, 280, 335]),
    "r3": ("Респондент 3 — строгая оценка", [60, 125, 200, 255, 305, 370]),
    "r4": ("Респондент 4 — осторожная оценка", [55, 115, 185, 245, 285, 345]),
}


def vote_row(value: float, bounds: list[float]) -> list[int]:
    """Индексы термов, за которые респондент голосует на значении value."""
    own = sum(1 for b in bounds if value >= b)
    near = [k for k, b in enumerate(bounds) if abs(value - b) <= NEAR]
    return sorted({own, *[t for k in near for t in (k, k + 1)]})


def make(name: str, bounds: list[float], values: list[float], keys: list[str]) -> dict:
    votes = {str(v): {t: int(i in vote_row(v, bounds)) for i, t in enumerate(keys)} for v in values}
    return {"respondent": name, "note": "демонстрационная анкета", "votes": votes}


def main() -> None:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    keys, values = [t["key"] for t in spec["terms"]], spec["values"]
    for rid, (name, bounds) in RESPONDENTS.items():
        (OUT / f"{rid}.json").write_text(json.dumps(make(name, bounds, values, keys), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"записано {len(RESPONDENTS)} демонстрационные анкеты в {OUT}")


if __name__ == "__main__":
    main()
