"""Подключение библиотек предыдущих лабораторных работ (ЛР3, ЛР4, ЛР5, ЛР6, ЛР8)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for folder in ("3-likesdislikes", "4-search", "5-dialogue", "6-dictsearch", "8-typos"):
    location = str(HERE.parent / folder)
    if location not in sys.path:
        sys.path.insert(0, location)
