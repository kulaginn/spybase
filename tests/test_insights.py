import unittest

from spybase import insights as m


class TestInsights(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"brand": "A", "country": "PL", "domain": "a.example", "cta": "Kup", "count": 4},
            {"brand": "A", "country": "IT", "domain": "a.example", "cta": "Vai", "count": 1},
            {"brand": "B", "country": "PL", "domain": "b.example", "cta": "Kup", "count": 1},
        ]

    def test_frequency(self):
        self.assertEqual(list(m.distribution(self.rows, "country").items()), [("PL", 2), ("IT", 1)])

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "description_ru"):
            m.validate(self.rows)

    def test_shares(self):
        self.assertEqual(m.shares([], "country"), {})
        self.assertEqual(m.shares(self.rows, "country")["PL"], 66.67)

    def test_markets(self):
        self.assertEqual(m.markets(self.rows)["A"], ["IT", "PL"])

    def test_international(self):
        self.assertEqual(list(m.international(self.rows)), ["A"])

    def test_buttons(self):
        self.assertEqual(m.button_report(self.rows)["PL"], {"Kup": 2})

    def test_shared(self):
        self.assertEqual(m.shared_domains(self.rows), {"a.example": 2})

    def test_variant(self):
        rows = self.rows + self.rows[:1]
        self.assertEqual(m.local_variants(rows), [{"brand": "A", "country": "PL", "cards": 2}])

    def test_repeats(self):
        self.assertEqual(m.repeats(self.rows), 3)
        with self.assertRaises(ValueError):
            m.repeats([{"count": 0}])

    def test_balance(self):
        log = {"new_ads": 38, "updated": 46, "rejected": 3, "received": 87}
        self.assertTrue(m.reconcile(log))
        self.assertFalse(m.reconcile(dict(log, received=88)))

    def test_country(self):
        self.assertEqual(len(m.select_country(self.rows, " pl ")), 2)
        self.assertEqual(m.select_country(self.rows, "FR"), [])

    def test_report(self):
        data = [dict(r, description_ru="Описание") for r in self.rows]
        self.assertEqual(m.report(data)["cards"], 3)
        self.assertEqual(m.report([])["country_pct"], {})

    def test_sample(self):
        import json
        from pathlib import Path

        rows = json.loads(Path("data/ad_examples.json").read_text(encoding="utf-8"))
        result = m.report(rows)
        self.assertEqual(result["country"], {"PL": 6, "IT": 2, "EC": 2, "CA": 1, "GB": 1})

    def test_order(self):
        rows = [dict(r, description_ru="Текст") for r in self.rows]
        self.assertEqual(m.report(rows), m.report(rows[::-1]))

    def test_spaces(self):
        with self.assertRaisesRegex(ValueError, "brand"):
            m.validate([dict(self.rows[0], brand="   ")])

    def test_rounding(self):
        rows = [{"brand": key} for key in "ABC"]
        self.assertAlmostEqual(sum(m.shares(rows, "brand").values()), 100, delta=0.02)
