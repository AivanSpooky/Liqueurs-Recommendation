"""Проверки целостности онтологии и запросы SPARQL, которые используют её связи."""
from rdflib.namespace import OWL, RDF, RDFS

from .model import FEATURES, NS

PREFIX = "PREFIX liq: <%s> PREFIX rdfs: <%s> PREFIX rdf: <%s> " % (NS, RDFS, RDF)

BY_GROUP = PREFIX + """
SELECT ?group (COUNT(DISTINCT ?drink) AS ?n) WHERE {
  ?top rdfs:subClassOf liq:Liqueur . ?top rdfs:label ?group .
  ?leaf rdfs:subClassOf* ?top . ?drink rdf:type ?leaf .
} GROUP BY ?group ORDER BY ?group"""

SWEETER = PREFIX + """
SELECT ?name WHERE {
  ?drink liq:hasSugarClass ?cls . ?cls liq:sweeterThan+ liq:SugarClass_umerennyi .
  ?drink rdf:type/rdfs:subClassOf* liq:Taste_F . ?drink rdfs:label ?name .
} ORDER BY ?name"""

FEATURES_OF = PREFIX + """
SELECT ?name WHERE { ?f liq:isFeatureOf liq:Liqueur . ?f rdfs:label ?name . } ORDER BY ?name"""


def taxonomy_classes(graph):
    return [c for c in graph.subjects(RDF.type, OWL.Class) if str(c).startswith(str(NS.Taste_))]


def depth(graph, cls):
    parent = graph.value(cls, RDFS.subClassOf)
    return 0 if parent == NS.Liqueur else 1 + depth(graph, parent)


def levels(graph):
    found = [depth(graph, c) + 1 for c in taxonomy_classes(graph)]
    return tuple(found.count(level) for level in (1, 2, 3))


def drinks(graph):
    return sorted(set(graph.subjects(NS.producedIn, None)))


def leaf_types(graph, drink):
    leaves = [t for t in graph.objects(drink, RDF.type) if str(t).startswith(str(NS.Taste_))]
    return [t for t in leaves if not set(graph.subjects(RDFS.subClassOf, t))]


def problems(graph):
    """Список нарушений. Пустой список означает, что онтология согласована с датасетом."""
    single_parent = [c for c in taxonomy_classes(graph) if len(set(graph.objects(c, RDFS.subClassOf))) != 1]
    typed = [d for d in drinks(graph) if len(leaf_types(graph, d)) != 1]
    unvalued = [d for d in drinks(graph) for f in FEATURES if graph.value(d, NS[f[3]]) is None]
    unlinked = [f for f in graph.subjects(RDF.type, NS.Feature) if (f, NS.isFeatureOf, NS.Liqueur) not in graph]
    return [f"нарушение: {kind} {item}" for kind, items in (("родитель", single_parent), ("тип", typed), ("значение", unvalued), ("признак", unlinked)) for item in items]


def query(graph, text):
    return [tuple(str(v) for v in row) for row in graph.query(text)]
