"""ЛР9. Сборка онтологии ликёров: python build_ontology.py

Пишет в out/ файлы liqueurs.owl (OWL в RDF/XML, открывается в Protégé и других
редакторах), liqueurs.ttl, таблицы nodes.csv и edges.csv, сводку и рисунки.
"""
import csv
import sys
from pathlib import Path

from ontology import checks, export, figures
from ontology.model import OntologyBuilder, project_root

OUT = Path(__file__).resolve().parent / "out"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    graph = OntologyBuilder.from_project(project_root()).build()
    export.write(graph, OUT), figures.draw(graph, OUT)
    report(graph)
    return 1 if checks.problems(graph) else 0


def report(graph):
    stats = export.summary(graph) | dict(zip(("классов L1", "классов L2", "классов L3"), checks.levels(graph)))
    export.table(OUT / "summary.csv", ("показатель", "значение"), stats.items())
    print("\n".join(f"{k}: {v}" for k, v in stats.items()))
    print("\n".join(checks.problems(graph)) or "проверки целостности пройдены")
    queries(graph)


def queries(graph):
    for title, text in (("ликёров в группах L1", checks.BY_GROUP), ("фруктовые слаще умеренных", checks.SWEETER), ("признаки ликёра", checks.FEATURES_OF)):
        print(f"\n{title}:", "; ".join(" — ".join(row) for row in checks.query(graph, text)))


if __name__ == "__main__":
    raise SystemExit(main())
