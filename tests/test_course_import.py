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

    def test_retry_after_failure(self):
        real = collector.save

        def fail_after_one(con, ad):
            if self.totals()[0]:
                raise RuntimeError("interrupted")
            return real(con, ad)

        with patch.object(collector, "save", side_effect=fail_after_one), self.assertRaises(RuntimeError):
            self.batch()
        self.assertIs(collector.save, real)
        self.assertEqual(self.totals(), (0, None))
        self.assertIsNotNone(self.batch())

    def test_old_call(self):
        collector.collect(self.con, self.rows)
        self.assertEqual(self.totals(), (38, 84))

    def test_favorites(self):
        self.batch()
        ad = repository.search(self.con, repository.AdFilter(country="PL"))["items"][0]
        self.assertTrue(repository.add_favorite(self.con, "demo1", ad["id"]))
        self.assertFalse(repository.add_favorite(self.con, "demo1", ad["id"]))
        self.assertEqual(repository.favorites(self.con, "demo2"), [])
        self.assertTrue(repository.remove_favorite(self.con, "demo1", ad["id"]))

    def test_persistent_batch(self):
        import tempfile
        from contextlib import closing
        from pathlib import Path

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.db"
            with closing(db.connect(path)) as first:
                collector.collect_batch(first, self.rows, "persist")
            with closing(db.connect(path)) as second:
                reordered = [dict(reversed(list(row.items()))) for row in self.rows]
                self.assertIsNone(collector.collect_batch(second, reordered, "persist"))
                self.assertEqual(second.execute("SELECT SUM(seen_count) FROM ads").fetchone()[0], 84)

    def test_blank_source(self):
        with self.assertRaises(ValueError):
            collector.collect_batch(self.con, self.rows, "a", " ")
