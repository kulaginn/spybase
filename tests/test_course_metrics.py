import unittest
from datetime import datetime, timedelta, timezone

from spybase import analytics, collector, db, repository


class MetricsTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, tzinfo=timezone.utc)

    def active(self, seconds):
        return analytics.is_active((self.now - timedelta(seconds=seconds)).isoformat(), self.now)

    def test_current_instant(self):
        self.assertTrue(self.active(0))

    def test_future(self):
        self.assertFalse(self.active(-1))

    def test_midnight(self):
        self.assertEqual(analytics.days_active("2026-10-01T23:59Z", "2026-10-02T00:01Z"), 1)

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
