"""Exercise fail-closed checks without changing accepted results or running AVL."""
import copy
import unittest
from unittest.mock import patch
import audit


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = audit.read(audit.CURRENT)

    def test_baseline_and_mission_failure(self):
        rows = audit.validate(self.state)
        self.assertIs(rows[0]["mission_goal_all_satisfied"], False)
        self.assertEqual(rows[0]["status"], "VALID_RESEARCH_CASE")
        self.assertEqual(audit.render(self.state, rows), audit.REPORT.read_text(encoding="utf-8"))

    def test_duplicate(self):
        a = self.state["accepted"][0]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.check_case(a,[a["id"]],set())

    def test_wrong_archive(self):
        s = copy.deepcopy(self.state)
        s["accepted"][0]["raw_gzip"]["BMS"] = "0"*64
        with self.assertRaisesRegex(ValueError, "damaged archive"):
            audit.validate(s)

    def test_omitted_check(self):
        s = copy.deepcopy(self.state)
        s["accepted"][0]["checks"].pop()
        with self.assertRaisesRegex(ValueError, "integrity checks"):
            audit.validate(s)

    def test_wrong_next(self):
        s = copy.deepcopy(self.state)
        s["next"] = {"id":s["accepted"][1]["id"]}
        with patch.object(audit,"check_case",return_value=None):
            with self.assertRaisesRegex(ValueError,"repeat submission"):
                audit.validate(s)

    def test_wrong_total(self):
        s = copy.deepcopy(self.state)
        s["total"] = 14
        with self.assertRaisesRegex(ValueError,"plan"):
            audit.validate(s)

if __name__=="__main__":
    unittest.main(verbosity=2)
