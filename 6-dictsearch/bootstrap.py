"""Подключение лексикона ЛР5: алиасы ликёров берутся из ../5-dialogue (как ЛР4 → ЛР3)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LR5_DIR = HERE.parent / "5-dialogue"

if str(LR5_DIR) not in sys.path:
    sys.path.insert(0, str(LR5_DIR))
