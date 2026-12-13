"""ЛР9. Онтология предметной области «ликёры» в виде RDF-графа со словарём OWL.

Классы онтологии повторяют таксономию вкуса из ЛР1: Ликёр → 5 групп L1 → 12 групп L2 → 24 группы L3.
Ликёры каталога являются экземплярами листовых классов. Признаки описаны отдельными
сущностями класса «Признак» и связаны с классом «Ликёр» отношением «является признаком».
"""
import json
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, RDFS, XSD

NS = Namespace("http://liqueurs.example.org/ontology#")
SUGAR_ORDER = ("малосладкий", "умеренный", "сладкий", "crème")
FEATURES = (
    ("abv", "Крепость", "abv_pct", "abvPct", XSD.decimal, "% об."),
    ("sugar", "Содержание сахара", "sugar_gpl", "sugarGpl", XSD.decimal, "г/л"),
    ("volume", "Объём бутылки", "volume_l", "volumeL", XSD.decimal, "л"),
    ("bitter", "Выраженная горечь", "bitter", "isBitter", XSD.boolean, ""),
    ("wood", "Контакт с деревом", "wood_contact", "woodContact", XSD.boolean, ""),
)
LINKED = (
    ("country", "Страна производства", "Country", "Страна", "producedIn", "произведён в стране"),
    ("producer", "Производитель", "Producer", "Производитель", "producedBy", "выпускает производитель"),
    ("sugarClass", "Класс сладости", "SugarClass", "Класс сладости", "hasSugarClass", "имеет класс сладости"),
)


def slug(text):
    """Латинский фрагмент IRI из произвольной строки."""
    table = str.maketrans("абвгдеёжзийклмнопрстуфхцчшщъыьэюя", "abvgdeejziiklmnoprstufhccss_y_eua")
    return "".join(c if c.isascii() and c.isalnum() else "_" for c in text.casefold().translate(table)).strip("_")


class OntologyBuilder:
    """Строит граф по датасету ЛР1 и базе коктейлей ЛР5."""

    def __init__(self, records, cocktails):
        self.records, self.cocktails, self.graph = records, cocktails, Graph()
        self.graph.bind("liq", NS), self.graph.bind("owl", OWL)

    @classmethod
    def from_project(cls, root):
        dataset = json.loads((root / "1-dataset" / "dataset.json").read_text(encoding="utf-8"))
        cocktails = json.loads((root / "5-dialogue" / "data" / "cocktails.json").read_text(encoding="utf-8"))
        return cls(dataset["records"], cocktails["cocktails"])

    def build(self):
        for step in (self.header, self.taxonomy, self.features, self.linked_classes, self.liqueurs, self.drinks_in_cocktails):
            step()
        return self.graph

    def add(self, subject, predicate, value):
        self.graph.add((subject, predicate, value))

    def entity(self, iri, kind, label, comment=None):
        self.add(iri, RDF.type, kind), self.add(iri, RDFS.label, Literal(label, lang="ru"))
        self.add(iri, RDFS.comment, Literal(comment, lang="ru")) if comment else None
        return iri

    def header(self):
        self.entity(NS.Liqueur, OWL.Class, "Ликёр", "Корень таксономии вкуса из ЛР1")
        self.entity(NS.Feature, OWL.Class, "Признак", "Характеристика, которой описывается ликёр")
        self.entity(NS.isFeatureOf, OWL.ObjectProperty, "является признаком")
        self.add(NS.isFeatureOf, RDFS.domain, NS.Feature)
        self.entity(NS.featureOf, OWL.AnnotationProperty, "соответствует признаку")

    def taxonomy(self):
        for record in self.records:
            self.taxon_path(record["taste"])

    def taxon_path(self, taste):
        codes, names, parent = taste["id_path"].split("-"), (taste["l1"], taste["l2"], taste["l3"]), NS.Liqueur
        for depth, name in enumerate(names, start=1):
            parent = self.taxon("-".join(codes[:depth]), name, parent)

    def taxon(self, code, name, parent):
        iri = NS["Taste_" + code.replace("-", "_")]
        self.entity(iri, OWL.Class, name), self.add(iri, RDFS.subClassOf, parent)
        return iri

    def features(self):
        self.feature("taste", "Вкус", "Положение в таксономии вкуса. Задаётся классом экземпляра")
        for key, label, _, prop, datatype, unit in FEATURES:
            self.data_property(self.feature(key, label, unit and f"Единица измерения {unit}"), prop, label, datatype)

    def feature(self, key, label, comment=None):
        iri = self.entity(NS["Feature_" + key], OWL.NamedIndividual, label, comment)
        self.add(iri, RDF.type, NS.Feature), self.add(iri, NS.isFeatureOf, NS.Liqueur)
        return iri

    def data_property(self, feature, prop, label, datatype):
        self.entity(NS[prop], OWL.DatatypeProperty, label.casefold())
        self.add(NS[prop], RDFS.domain, NS.Liqueur), self.add(NS[prop], RDFS.range, datatype)
        self.add(NS[prop], NS.featureOf, feature), self.add(NS[prop], RDF.type, OWL.FunctionalProperty)

    def linked_classes(self):
        for key, label, cls, cls_label, prop, prop_label in LINKED:
            feature = self.feature(key, label)
            self.entity(NS[cls], OWL.Class, cls_label), self.object_property(NS[prop], prop_label, NS[cls])
            self.add(NS[prop], NS.featureOf, feature)
        self.sugar_scale()

    def object_property(self, prop, label, target):
        self.entity(prop, OWL.ObjectProperty, label), self.add(prop, RDF.type, OWL.FunctionalProperty)
        self.add(prop, RDFS.domain, NS.Liqueur), self.add(prop, RDFS.range, target)

    def sugar_scale(self):
        """Лингвистическая переменная ЛР1 по сахару. Термы упорядочены отношением «слаще, чем»."""
        self.entity(NS.sweeterThan, OWL.ObjectProperty, "слаще, чем"), self.add(NS.sweeterThan, RDF.type, OWL.TransitiveProperty)
        terms = [self.individual(NS.SugarClass, "SugarClass_", name) for name in SUGAR_ORDER]
        for lower, higher in zip(terms, terms[1:]):
            self.add(higher, NS.sweeterThan, lower)
        self.closed(NS.SugarClass, terms)

    def closed(self, cls, members):
        listing = BNode()
        Collection(self.graph, listing, members)
        self.add(cls, OWL.oneOf, listing)

    def individual(self, cls, prefix, label):
        iri = self.entity(NS[prefix + slug(label)], OWL.NamedIndividual, label)
        self.add(iri, RDF.type, cls)
        return iri

    def liqueurs(self):
        for record in self.records:
            self.liqueur(record)

    def liqueur(self, record):
        iri = self.entity(NS[record["id"]], OWL.NamedIndividual, record["name"], record.get("notes"))
        self.add(iri, RDF.type, NS["Taste_" + record["taste"]["id_path"].replace("-", "_")])
        self.values(iri, record), self.links(iri, record)

    def values(self, iri, record):
        for _, _, field, prop, datatype, _ in FEATURES:
            self.add(iri, NS[prop], Literal(record[field], datatype=datatype))

    def links(self, iri, record):
        self.add(iri, NS.producedIn, self.individual(NS.Country, "Country_", record["country"]))
        self.add(iri, NS.producedBy, self.individual(NS.Producer, "Producer_", record["producer"]))
        self.add(iri, NS.hasSugarClass, NS["SugarClass_" + slug(record["sugar_class"])])

    def drinks_in_cocktails(self):
        self.entity(NS.Cocktail, OWL.Class, "Коктейль", "Коктейли из базы ЛР5")
        self.entity(NS.containsLiqueur, OWL.ObjectProperty, "содержит ликёр")
        self.add(NS.containsLiqueur, RDFS.domain, NS.Cocktail), self.add(NS.containsLiqueur, RDFS.range, NS.Liqueur)
        for cocktail in self.cocktails:
            self.cocktail(cocktail)

    def cocktail(self, cocktail):
        iri = self.individual(NS.Cocktail, "Cocktail_", cocktail["name"])
        for key in cocktail["liqueurs"]:
            self.add(iri, NS.containsLiqueur, NS[key])


def project_root():
    return Path(__file__).resolve().parents[2]
