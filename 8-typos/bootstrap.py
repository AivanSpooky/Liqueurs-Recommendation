"""Подключение данных и нормализации ЛР5 (как ЛР4 подключает ЛР3)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LR5 = HERE.parent / "5-dialogue"
for location in (str(HERE), str(LR5)):
    if location not in sys.path:
        sys.path.insert(0, location)
