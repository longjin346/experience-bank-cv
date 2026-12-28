"""Run from the skill folder with python -B -m unittest discover -s tests."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_cv as cv


class Checks(unittest.TestCase):
    def setUp(self):
        self.bank = {"text": "SQL and Excel. 9 to 3 hours. 8% to 5%. 1.5 million orders.",
                     "rejected": ["3%", "17 hours"], "banned": [("Project Hazel", "pilot")]}
        self.rep = cv.Report()

    def numbers(self, text):
        cv.check_numbers(text, self.bank, self.rep)
        return [i["level"] for i in self.rep.items]

    def test_rejected_percentage(self):
        self.assertEqual(self.numbers("3%"), ["FAIL"])

    def test_valid_hours(self):
        self.assertEqual(self.numbers("9 to 3 hours"), [])

    def test_scale(self):
        self.assertEqual(self.numbers("1,500,000 orders"), [])

    def test_reverse(self):
        self.numbers("3 to 9 hours")
        self.assertTrue(any("reverse" in i["message"] for i in self.rep.items))

    def test_both_directions(self):
        self.bank["text"] += " 3 to 9 hours."
        self.assertEqual(self.numbers("3 to 9 hours"), [])

    def test_count(self):
        self.assertEqual(self.numbers("Processed 12345678 orders"), ["FAIL"])

    def test_contact(self):
        self.assertEqual(self.numbers("Boston | +1 202 555 0142 | mira@example.com"), [])

    def test_private_alias(self):
        for label in ["project_Hazel", "Project.Hazel", "PROJECT-HAZEL"]:
            rep = cv.Report()
            cv.check_banned(label, self.bank, rep)
            self.assertEqual(rep.items[0]["level"], "FAIL")

    def test_unrelated_name(self):
        cv.check_banned("Project Hazelnut", self.bank, self.rep)
        self.assertFalse(self.rep.items)

    def test_skill_outside_keywords(self):
        cv.check_skills("Skills\nTools: SQL, Excel, Tableau", self.bank, self.rep)
        self.assertEqual(len(self.rep.items), 1)
        self.assertIn("Tableau", self.rep.items[0]["message"])

    def test_keyword_in_summary(self):
        with patch.object(Path, "read_text", return_value="must: Tableau"):
            cv.check_keywords("Built Tableau reports", self.bank, "terms", self.rep)
        self.assertEqual(self.rep.items[0]["check"], "evidence")

    def test_progress_is_not_evidence(self):
        with patch.object(Path, "read_text", return_value="## Interview progress\nAsk about 71 orders and Tableau"):
            self.bank = cv.load_bank("bank")
        self.assertNotIn("Tableau", self.bank["text"])
        self.assertEqual(self.numbers("71 orders"), ["FAIL"])
