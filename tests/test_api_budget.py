import pathlib
import tempfile
import unittest

from scripts.api_budget import CAP_USD, Budget


def tmp() -> pathlib.Path:
    return pathlib.Path(tempfile.mkdtemp()) / "api_cost.json"


class TestBudget(unittest.TestCase):
    def test_cap_is_ten(self):
        self.assertEqual(CAP_USD, 10.0)

    def test_budget_refuses_over_cap(self):
        b = Budget(tmp())
        b.add("official", 9.6, "x", "2026-12-14")
        self.assertFalse(b.can_spend(0.5, "2026-12-20"))
        self.assertTrue(b.can_spend(0.4, "2026-12-20"))

    def test_budget_month_rollover(self):
        b = Budget(tmp())
        b.add("official", 9.9, "x", "2026-12-31")
        self.assertTrue(b.can_spend(5.0, "2027-01-01"))

    def test_spent_sums_both_services(self):
        b = Budget(tmp())
        b.add("twitterapi", 0.3, "", "2026-12-15")
        b.add("official", 0.5, "", "2026-12-15")
        self.assertAlmostEqual(b.spent("2026-12"), 0.8)

    def test_persists_to_file(self):
        p = tmp()
        Budget(p).add("official", 1.0, "a", "2026-12-15")
        self.assertAlmostEqual(Budget(p).spent("2026-12"), 1.0)


if __name__ == "__main__":
    unittest.main()
