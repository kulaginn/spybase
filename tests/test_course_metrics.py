import unittest
from datetime import datetime, timedelta, timezone

from spybase import analytics, collector, db, repository


class MetricsTests(unittest.TestCase):
    def test_search_reconciliation(self):
        con = db.connect(":memory:")
        self.addCleanup(con.close)
        collector.collect(con, collector.load_json("data/demo_ads.json"))
        for country, expected in [("", 38), ("PL", 4)]:
            for days in [0, 1, 2, 5, 10]:
                with self.subTest(country=country, days=days):
                    rows = repository.search(con, repository.AdFilter(country=country, limit=100))
                    self.assertEqual(rows["total"], expected)
                    wanted = [r["id"] for r in rows["items"] if r["days_active"] >= days]
                    query = repository.AdFilter(country=country, min_days=days, limit=100)
                    result = repository.search(con, query)
                    self.assertEqual(result["total"], len(wanted))
                    self.assertEqual([r["id"] for r in result["items"]], wanted)
