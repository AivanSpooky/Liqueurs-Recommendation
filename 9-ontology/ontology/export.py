"""Выгрузка онтологии: OWL (RDF/XML), Turtle, таблицы узлов и связей, сводка и проверки."""
import csv
from collections import Counter

from rdflib.namespace import OWL, RDF, RDFS

from .model import NS

RELATIONS = {RDFS.subClassOf: "является подклассом", RDF.type: "является экземпляром класса",
             NS.isFeatureOf: "является признаком", RDFS.domain: "область определения", RDFS.range: "область значений"}


def label(graph, node):
    return str(graph.value(node, RDFS.label) or str(node).split("#")[-1])


def named(graph, node):
    return str(node).startswith(str(NS))


def edges(graph):
    """Связи между именованными сущностями онтологии с русскими подписями."""
    for s, p, o in sorted(graph):
        if named(graph, s) and named(graph, o) and p != NS.featureOf and (p != RDF.type or named(graph, o)):
            yield label(graph, s), relation(graph, p), label(graph, o)


def relation(graph, predicate):
    return RELATIONS.get(predicate) or label(graph, predicate)


def kinds(graph):
    classes = set(graph.subjects(RDF.type, OWL.Class))
    individuals = set(graph.subjects(RDF.type, OWL.NamedIndividual))
    properties = {p for kind in (OWL.ObjectProperty, OWL.DatatypeProperty) for p in graph.subjects(RDF.type, kind)}
    return classes, individuals, properties


def nodes(graph):
    classes, individuals, properties = kinds(graph)
    for kind, items in (("класс", classes), ("экземпляр", individuals), ("свойство", properties)):
        yield from sorted((str(i).split("#")[-1], label(graph, i), kind) for i in items)


def summary(graph):
    classes, individuals, properties = kinds(graph)
    counter = Counter(relation(graph, p) for _, p, _ in edges_raw(graph))
    return {"триплетов": len(graph), "классов": len(classes), "экземпляров": len(individuals),
            "свойств": len(properties), **{f"связей «{k}»": v for k, v in sorted(counter.items())}}


def edges_raw(graph):
    return [(s, p, o) for s, p, o in graph if named(graph, s) and named(graph, o) and p != NS.featureOf]


def write(graph, out):
    out.mkdir(exist_ok=True)
    graph.serialize(out / "liqueurs.owl", format="xml", encoding="utf-8")
    graph.serialize(out / "liqueurs.ttl", format="turtle", encoding="utf-8")
    table(out / "edges.csv", ("субъект", "отношение", "объект"), edges(graph))
    table(out / "nodes.csv", ("идентификатор", "подпись", "вид"), nodes(graph))


def table(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(head), writer.writerows(rows)
