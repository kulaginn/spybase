"""Тесты сборщика (Рязанцев Д.)."""

import pytest

from spybase import collector


def raw(**kw):
    base = {"id": "a1", "is_ad": True, "advertiser": "@Brand", "country": "ar", "caption": "  hola   mundo ",
            "seen_at": "2026-11-01T10:00:00+00:00",
            "landing": "https://www.shop.example/p?utm_source=tt&id=5&ttclid=zz"}
    base.update(kw)
    return base


def test_normalize_cleans_fields():
    ad = collector.normalize(raw())
    assert ad.advertiser == "brand"
    assert ad.country == "AR"
    assert ad.caption == "hola mundo"
    assert ad.landing_url == "https://www.shop.example/p?id=5"
    assert ad.landing_domain == "shop.example"


@pytest.mark.parametrize("kw, reason", [
    ({"is_ad": False}, "не реклама"),
    ({"id": ""}, "идентификатора"),
    ({"advertiser": ""}, "рекламодателя"),
    ({"country": "ARG"}, "код страны"),
])
def test_normalize_rejects(kw, reason):
    with pytest.raises(ValueError, match=reason):
        collector.normalize(raw(**kw))


def test_collect_counts_and_dedup(con):
    rep = collector.collect(con, [raw(), raw(seen_at="2026-11-05T10:00:00+00:00"), raw(id="x", is_ad=False)])
    assert (rep.received, rep.new_ads, rep.updated, rep.rejected) == (3, 1, 1, 1)
    row = con.execute("SELECT first_seen, last_seen, seen_count FROM ads").fetchone()
    assert row["first_seen"].startswith("2026-11-01") and row["last_seen"].startswith("2026-11-05")
    assert row["seen_count"] == 2
    assert con.execute("SELECT count(*) FROM collect_log").fetchone()[0] == 1


def test_only_paid_ads_in_db(filled):
    assert filled.execute("SELECT count(*) FROM ads WHERE source_id LIKE 'organic%'").fetchone()[0] == 0


def test_reverse_order_and_time_zones(con):
    collector.collect(con, [raw(seen_at="2026-11-02T03:00:00+03:00"), raw(seen_at="2026-11-01T00:00:00Z")])
    row = con.execute("SELECT first_seen, last_seen FROM ads").fetchone()
    assert tuple(row) == ("2026-11-01T00:00:00+00:00", "2026-11-02T00:00:00+00:00")


def test_bad_records_do_not_stop_import(con):
    rows = [None, raw(is_ad="false"), raw(seen_at="bad"), raw(landing="ftp://test.example"), raw()]
    report = collector.collect(con, rows)
    assert (report.received, report.rejected, report.new_ads) == (5, 4, 1)


def test_json_with_bom(tmp_path):
    path = tmp_path / "demo.json"
    path.write_text('[{"caption":"Пример"}]', encoding="utf-8-sig")
    assert collector.load_json(path) == [{"caption": "Пример"}]


def test_out_of_range_utc_does_not_abort_import(con):
    report = collector.collect(con, [raw(seen_at="0001-01-01T00:00:00+05:00"), raw()])
    assert report.rejected == 1 and report.new_ads == 1


def test_landing_keeps_distinct_parameters():
    url, domain = collector.clean_url("shop.example/p?gclid=ad&gclid_backup=x&ttclid=1&id=2&id=3&UTM_X=4")
    assert url == "https://shop.example/p?gclid_backup=x&id=2&id=3"
    assert domain == "shop.example"


def test_zero_id_and_invalid_types(con):
    report = collector.collect(con, [raw(id=0), raw(id="0"), raw(id=True), raw(id=["0"]), raw(id={})])
    assert (report.new_ads, report.updated, report.rejected) == (1, 1, 3)
