"""Подключение библиотек предыдущих лабораторных работ."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for folder in ("3-likesdislikes", "4-search", "5-dialogue"):
    location = str(HERE.parent / folder)
    if location not in sys.path:
        sys.path.insert(0, location)
