"""Собирает словарь ЛР6 из датасета ЛР1: наименование объекта + числовое значение признака.

Запуск: python tools/build_dictionary.py
Признак словаря — сладость (сахар, г/л): она описывается лингвистической переменной.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT.parent / "1-dataset" / "dataset.json"
TARGET = ROOT / "data" / "dictionary.json"


def build() -> dict:
    records = json.loads(DATASET.read_text(encoding="utf-8"))["records"]
    objects = [{"id": r["id"], "name": r["name"], "sugar_gpl": r["sugar_gpl"]} for r in records]
    feature = {"key": "sugar", "label": "сладость", "unit": "г/л", "field": "sugar_gpl"}
    return {"object": "ликёр", "feature": feature, "objects": objects}


def main() -> None:
    TARGET.write_text(json.dumps(build(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"словарь записан: {TARGET} ({len(build()['objects'])} объектов)")


if __name__ == "__main__":
    main()
