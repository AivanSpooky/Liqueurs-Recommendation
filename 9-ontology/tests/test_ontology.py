"""Структура онтологии: таксономия, экземпляры, признаки и чтение OWL обратно."""
import tempfile
import unittest
from pathlib import Path

from rdflib import Graph

from tests.support import graph
from ontology import checks
from ontology.model import NS


class OntologyTest(unittest.TestCase):
    def test_taxonomy_levels_match_lab1(self):
        self.assertEqual(checks.levels(graph()), (5, 12, 24))

    def test_every_liqueur_is_instance_of_one_leaf(self):
        self.assertEqual(len(checks.drinks(graph())), 30)
        self.assertEqual(checks.leaf_types(graph(), NS.L25), [NS.Taste_R_F_R])

    def test_features_are_linked_to_liqueur(self):
        names = [row[0] for row in checks.query(graph(), checks.FEATURES_OF)]
        self.assertIn("Крепость", names)
        self.assertEqual(len(names), 9)

    def test_no_problems(self):
        self.assertEqual(checks.problems(graph()), [])

    def test_inherited_membership(self):
        groups = dict(checks.query(graph(), checks.BY_GROUP))
        self.assertEqual(groups["Фруктовые"], "11")

    def test_owl_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "o.owl"
            graph().serialize(path, format="xml", encoding="utf-8")
            self.assertEqual(len(Graph().parse(path, format="xml")), len(graph()))


if __name__ == "__main__":
    unittest.main()
