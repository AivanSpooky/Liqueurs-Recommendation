"""Общие объекты тестов ЛР9."""
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ontology.model import OntologyBuilder, project_root  # noqa: E402


@lru_cache(maxsize=1)
def graph():
    return OntologyBuilder.from_project(project_root()).build()
