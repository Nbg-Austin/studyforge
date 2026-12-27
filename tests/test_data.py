import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DeckContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))
        cls.materials = json.loads((ROOT / "data" / "materials.json").read_text(encoding="utf-8"))

    def test_starter_deck_has_120_questions(self):
        self.assertEqual(len(self.questions), 120)

    def test_math_deck_has_100_questions(self):
        self.assertEqual(sum(q["subject"] == "高等数学" for q in self.questions), 100)

    def test_ids_are_unique_and_answers_are_in_range(self):
        ids = [q["id"] for q in self.questions]
        self.assertEqual(len(ids), len(set(ids)))
        for q in self.questions:
            self.assertGreaterEqual(q["answer"], 0)
            self.assertLess(q["answer"], len(q["options"]))
            self.assertTrue(q["question"].strip())
            self.assertTrue(q["explanation"].strip())

    def test_material_index_is_anonymous(self):
        raw = (ROOT / "data" / "materials.json").read_text(encoding="utf-8")
        self.assertNotIn("D:\\", raw)
        self.assertNotIn("C:\\", raw)
        self.assertGreater(len(self.materials["subjects"]), 0)


if __name__ == "__main__":
    unittest.main()
