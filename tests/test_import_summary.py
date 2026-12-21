from spybase import collector, repository


def test_empty_summary(con):
    assert repository.import_summary(con) == dict.fromkeys(["runs", "received", "new_ads", "updated", "rejected"], 0)


def test_skipped_batch_not_counted(con):
    rows = collector.load_json("data/demo_ads.json")
    for key in ["a", "a", "b"]:
        collector.collect_batch(con, rows, key)
    assert repository.import_summary(con) == {
        "runs": 2, "received": 174, "new_ads": 38, "updated": 130, "rejected": 6,
    }
