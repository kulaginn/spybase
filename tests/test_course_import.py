import unittest
from unittest.mock import patch

from spybase import collector, db, repository


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.con = db.connect(":memory:")
        self.addCleanup(self.con.close)
        self.rows = collector.load_json("data/demo_ads.json")

    def batch(self, key="a"):
        return collector.collect_batch(self.con, self.rows, key)

    def totals(self):
        return tuple(self.con.execute("SELECT COUNT(*), SUM(seen_count) FROM ads").fetchone())

    def test_control(self):
        r = self.batch()
        self.assertEqual((r.received, r.new_ads, r.updated, r.rejected), (87, 38, 46, 3))

    def test_replay(self):
        self.batch()
        self.assertIsNone(self.batch())
        self.assertEqual(self.totals(), (38, 84))
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM collect_log").fetchone()[0], 1)

    def test_new_collection(self):
        self.batch()
        self.batch("b")
        self.assertEqual(self.totals(), (38, 168))

    def test_source_scope(self):
        self.batch()
        self.assertIsNotNone(collector.collect_batch(self.con, self.rows, "a", "sample2"))

    def test_conflict(self):
        self.batch()
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.batch()
        self.assertEqual(self.totals(), (38, 84))

    def test_blank(self):
        with self.assertRaises(ValueError):
            self.batch("  ")
