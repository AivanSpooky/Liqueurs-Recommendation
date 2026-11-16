"""Агрегация анкет ЛР6: голоса → µ-функции термов → границы диапазонов → terms.json.

Запуск: python anketa/aggregate.py
Читает anketa/anketa.json и anketa/responses/*.json. Пишет:
  data/terms.json        лингвистическая переменная «сладость» с границами и точками µ
  out/membership.csv     сводная таблица: суммы голосов и µ_i(x_j)
  out/membership.png     график функций принадлежности с границами термов
  report/img/lr6/membership.png — копия графика для отчёта
"""
from __future__ import annotations

import csv
import json
from bisect import bisect_right
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data", ROOT / "out"
REPORT_IMG = [ROOT.parent / "report" / "img" / "normcontrol" / "lr6", ROOT.parent / "report" / "img" / "lr6"]
STEP = 0.5


def load() -> tuple[dict, list[dict]]:
    spec = json.loads((ROOT / "anketa" / "anketa.json").read_text(encoding="utf-8"))
    paths = sorted((ROOT / "anketa" / "responses").glob("*.json"))
    return spec, [json.loads(p.read_text(encoding="utf-8")) for p in paths]


def votes(spec: dict, responses: list[dict]) -> dict[str, dict[str, int]]:
    """Сумма голосов a_ji = Σ_k a_ji^k по каждой паре (значение, терм)."""
    keys = [t["key"] for t in spec["terms"]]
    return {t: {str(v): sum(r["votes"][str(v)][t] for r in responses) for v in spec["values"]} for t in keys}


def mu_of(term: str, spec: dict, table: dict, count: int) -> list[tuple[float, float]]:
    """µ_i(x_j) = a_ji / K на точках сетки анкеты."""
    return [(float(v), table[term][str(v)] / count) for v in spec["values"]]


def interp(points: list[tuple[float, float]], x: float) -> float:
    """Кусочно-линейная функция принадлежности по точкам сетки."""
    xs = [p[0] for p in points]
    i = max(0, min(len(points) - 2, bisect_right(xs, x) - 1)) if len(points) > 1 else 0
    x0, x1, y0, y1 = *xs[i:i + 2], *map(lambda p: p[1], points[i:i + 2])
    return points[-1][1] if x >= xs[-1] else points[0][1] if x <= xs[0] else y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def boundary(pa: list[tuple[float, float]], pb: list[tuple[float, float]], lo: float, hi: float) -> float:
    """Граница соседних термов: точка пересечения их µ с переходом µa > µb → µa < µb."""
    xs = [lo + i * STEP for i in range(int((hi - lo) / STEP) + 1)]
    cross = next((x for x in xs[1:] if interp(pb, x) > interp(pa, x) and interp(pa, x - STEP) >= interp(pb, x - STEP)), None)
    return _refine(pa, pb, cross) if cross is not None else min(xs, key=lambda x: abs(interp(pa, x) - interp(pb, x)))


def _refine(pa: list[tuple[float, float]], pb: list[tuple[float, float]], x: float) -> float:
    da, db = interp(pa, x - STEP) - interp(pb, x - STEP), interp(pa, x) - interp(pb, x)
    return round(x - STEP * db / (db - da), 1) if db != da else x


def terms_json(spec: dict, mus: dict[str, list[tuple[float, float]]]) -> dict:
    keys = [t["key"] for t in spec["terms"]]
    lo, hi = spec["values"][0], spec["values"][-1]
    edges = [lo] + [boundary(mus[a], mus[b], lo, hi) for a, b in zip(keys, keys[1:])] + [hi]
    items = [dict(t, low=edges[i], high=edges[i + 1], mu=mus[t["key"]]) for i, t in enumerate(spec["terms"])]
    return {"feature": spec["feature"]["key"], "unit": spec["feature"]["unit"], "terms": items}


def write_csv(spec: dict, table: dict, mus: dict) -> None:
    header = ["терм", "ряд"] + [f"{v:g}" for v in spec["values"]]
    rows = [[t["key"], r] + [table[t["key"]][str(v)] if r == "Σ" else round(dict(mus[t["key"]])[float(v)], 2) for v in spec["values"]] for t in spec["terms"] for r in ("Σ", "µ")]
    with open(OUT / "membership.csv", "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([header, *rows])


def _draw(spec: dict, mus: dict, terms: dict) -> None:
    import matplotlib.pyplot as plt
    xs = range(int(spec["values"][0]), int(spec["values"][-1]) + 1)
    for t in terms["terms"]:
        plt.plot(list(xs), [interp(mus[t["key"]], x) for x in xs], label=t["label"])
        plt.axvline(t["high"], color="grey", ls=":", lw=0.8)


def _savepng() -> None:
    import matplotlib.pyplot as plt
    for target in [OUT / "membership.png", *(d / "membership.png" for d in REPORT_IMG)]:
        target.parent.mkdir(parents=True, exist_ok=True); plt.savefig(target, dpi=160)


def plot(spec: dict, mus: dict, terms: dict) -> None:
    import matplotlib.pyplot as plt
    _draw(spec, mus, terms)
    plt.xlabel("сахар, г/л"); plt.ylabel("µ"); plt.legend(fontsize=8); plt.ylim(0, 1.05); plt.tight_layout()
    _savepng(); plt.close()


def _save(spec: dict, table: dict, mus: dict, terms: dict) -> None:
    DATA.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
    (DATA / "terms.json").write_text(json.dumps(terms, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(spec, table, mus); plot(spec, mus, terms)


def _mus(spec: dict, table: dict, n: int) -> tuple[dict, dict]:
    mus = {t["key"]: mu_of(t["key"], spec, table, n) for t in spec["terms"]}
    return mus, terms_json(spec, mus)


def main() -> None:
    spec, responses = load()
    table = votes(spec, responses)
    mus, terms = _mus(spec, table, len(responses))
    _save(spec, table, mus, terms)
    print("границы:", ", ".join(f'{t["label"]} [{t["low"]:g}–{t["high"]:g}]' for t in terms["terms"]))


if __name__ == "__main__":
    main()
